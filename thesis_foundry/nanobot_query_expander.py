#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INTAKE = ROOT / '01_intake' / 'topic_spec_normalized.json'
OUTPUT = ROOT / '01_intake' / 'ranked_query_payload.json'
RUNS_ROOT = ROOT / 'tmp' / 'nanobot_runs'
GLOBAL_LOCK = RUNS_ROOT / 'nanobot.lock'
MODEL = 'gemma4:26b'
TIMEOUT_SECONDS = int(os.environ.get('NANOBOT_TIMEOUT_SEC', os.environ.get('NANOBOT_EXPANDER_TIMEOUT', '120')))
PROMPT_MODE = os.environ.get('NANOBOT_EXPANDER_PROMPT_MODE', 'minimal')
NANOBOT_CMD_OVERRIDE = os.environ.get('NANOBOT_CMD_OVERRIDE', '').strip()
NANOBOT_BASE_URL = os.environ.get('NANOBOT_BASE_URL', 'http://localhost:11434/v1').rstrip('/')

DEFAULT_PROMPT_TEMPLATE = '''Output labeled lines only.
No prose.
No markdown.
No JSON.
One suggestion per line.
Allowed labels only:
CORE:
MECH:
PROXY:
TREND:
BRIDGE:
Examples:
CORE: micronized matrix versus sheet matrix host integration
MECH: ECM degradation fragments signaling repair recruitment
PROXY: matrikine biologic activity wound healing
TREND: matrisome-driven regenerative microenvironment comparison
BRIDGE: matrix format as an information-architecture variable in regeneration
Input main_thesis: {main_thesis}
Input thesis_type: {thesis_type}
Input domain: {domain}
Input support keywords: {seed_keywords}
'''

MINIMAL_PROMPT_TEMPLATE = DEFAULT_PROMPT_TEMPLATE


def iso_now():
    return datetime.now().isoformat()


def make_run_id():
    return f"expander_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def normalize_model_json_text(raw_text: str) -> str:
    if raw_text is None or not str(raw_text).strip():
        raise ValueError('raw text is empty')

    text = str(raw_text).replace('\ufeff', '').strip()

    if text.startswith('```json'):
        text = text[len('```json'):]
    elif text.startswith('```'):
        text = text[len('```'):]
    if text.endswith('```'):
        text = text[:-3]
    text = text.strip()

    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]

    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*\]', ']', text)
    text = text.replace('"thesis_tpye"', '"thesis_type"')
    return text.strip()


def parse_labeled_suggestions(raw_text: str) -> dict:
    buckets = {
        'core_suggestions': [],
        'mechanism_suggestions': [],
        'proxy_suggestions': [],
        'trend_suggestions': [],
        'creative_bridge_suggestions': [],
    }
    label_map = {
        'CORE:': 'core_suggestions',
        'MECH:': 'mechanism_suggestions',
        'PROXY:': 'proxy_suggestions',
        'TREND:': 'trend_suggestions',
        'BRIDGE:': 'creative_bridge_suggestions',
    }
    for raw_line in (raw_text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        for label, bucket in label_map.items():
            if line.startswith(label):
                value = line[len(label):].strip()
                if value:
                    buckets[bucket].append(value)
                break
    return buckets


def build_ranked_payload(spec: dict, suggestions: dict) -> dict:
    lane_map = [
        ('core_suggestions', 'queries_core', 'direct thesis match'),
        ('mechanism_suggestions', 'queries_mechanism', 'high mechanistic yield'),
        ('proxy_suggestions', 'queries_proxy', 'proxy evidence value'),
        ('trend_suggestions', 'queries_trend', 'recent framing'),
        ('creative_bridge_suggestions', 'queries_creative_bridge', 'creative plausible bridge'),
    ]

    payload = {
        'main_thesis': spec.get('main_thesis', '').strip(),
        'thesis_type': spec.get('thesis_type', '').strip(),
        'queries_core': [],
        'queries_mechanism': [],
        'queries_counter': [],
        'queries_proxy': [],
        'queries_trend': [],
        'queries_creative_bridge': [],
        'metadata': {
            'generator': 'nanobot+python',
            'style': 'mvp-laned',
            'domain': spec.get('target_domain', '').strip() or 'unknown',
        },
    }

    for suggestion_key, bucket_key, reason in lane_map:
        items = suggestions.get(suggestion_key) or []
        cleaned = []
        for idx, value in enumerate(items, start=1):
            text = str(value).strip()
            if not text:
                continue
            cleaned.append({
                'rank': idx,
                'query': text,
                'priority_reason': reason,
            })
        payload[bucket_key] = cleaned

    return payload


def extract_target_payload(stdout_text: str):
    try:
        return try_extract_json_object(stdout_text)
    except Exception as raw_exc:
        try:
            envelope = json.loads(stdout_text)
        except Exception as env_exc:
            raise ValueError(f'raw_stdout_parse_failed: {env_exc}') from raw_exc

        try:
            message = envelope['choices'][0]['message']
            content = message.get('content', '') or ''
        except Exception as exc:
            raise ValueError(f'envelope_parse_failed: {exc}') from raw_exc

        if not content.strip():
            raise ValueError('content_json_parse_failed: assistant content is empty') from raw_exc

        try:
            return try_extract_json_object(content)
        except Exception as content_exc:
            raise ValueError(f'content_json_parse_failed: {content_exc}') from raw_exc


def acquire_lock(run_id: str):
    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    if GLOBAL_LOCK.exists():
        info = GLOBAL_LOCK.read_text(encoding='utf-8').strip()
        raise RuntimeError(f'another expander run is active or stale lock exists: {info}')
    GLOBAL_LOCK.write_text(json.dumps({'run_id': run_id, 'pid': os.getpid(), 'started_at': iso_now()}, ensure_ascii=False, indent=2), encoding='utf-8')


def release_lock():
    if GLOBAL_LOCK.exists():
        GLOBAL_LOCK.unlink()


def main():
    run_id = make_run_id()
    run_dir = RUNS_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    prompt_path = run_dir / 'request_prompt.txt'
    stdout_path = run_dir / 'raw_stdout.txt'
    stderr_path = run_dir / 'raw_stderr.txt'
    result_path = run_dir / 'result.json'
    error_path = run_dir / 'error_summary.json'
    meta_path = run_dir / 'meta.json'
    lock_info_path = run_dir / 'lock.info'

    started_at = iso_now()
    success = False
    output_payload_path = None
    error_summary_path = None
    exit_code = 1
    command = [
        'python3', '-c',
        (
            'import json, urllib.request; '
            f"payload={{'model':'{MODEL}','messages':[{{'role':'user','content':open(r'{prompt_path}', 'r', encoding='utf-8').read()}}],'max_tokens':220,'temperature':0}}; "
            f"req=urllib.request.Request('{NANOBOT_BASE_URL}/chat/completions', data=json.dumps(payload).encode('utf-8'), headers={{'Content-Type':'application/json'}}); "
            f"resp=urllib.request.urlopen(req, timeout={TIMEOUT_SECONDS}); "
            "print(resp.read().decode('utf-8'))"
        )
    ]

    try:
        acquire_lock(run_id)
        lock_info_path.write_text(json.dumps({'run_id': run_id, 'pid': os.getpid(), 'started_at': started_at}, ensure_ascii=False, indent=2), encoding='utf-8')

        spec = load_json(INTAKE)
        seed_keywords = ', '.join((spec.get('keywords_support') or [])[:3])
        template = MINIMAL_PROMPT_TEMPLATE if PROMPT_MODE == 'minimal' else DEFAULT_PROMPT_TEMPLATE
        prompt = template.format(
            main_thesis=spec.get('main_thesis', '').strip(),
            thesis_type=spec.get('thesis_type', '').strip(),
            domain=spec.get('target_domain', '').strip(),
            seed_keywords=seed_keywords,
        )
        prompt_path.write_text(prompt, encoding='utf-8')

        if NANOBOT_CMD_OVERRIDE:
            command = ['python3', '-c', NANOBOT_CMD_OVERRIDE]
        proc = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        stdout_path.write_text(proc.stdout or '', encoding='utf-8')
        stderr_path.write_text(proc.stderr or '', encoding='utf-8')
        exit_code = proc.returncode

        if proc.returncode != 0:
            error_summary = {
                'run_id': run_id,
                'status': 'fail',
                'error_type': 'subprocess_error',
                'message': 'nanobot subprocess returned non-zero exit code',
                'stdout_path': str(stdout_path),
                'stderr_path': str(stderr_path),
                'exit_code': proc.returncode,
            }
            write_json(error_path, error_summary)
            error_summary_path = str(error_path)
            return 1

        raw_output = proc.stdout or ''
        suggestions = parse_labeled_suggestions(raw_output)
        if not any(suggestions.values()):
            error_summary = {
                'run_id': run_id,
                'status': 'fail',
                'error_type': 'labeled_suggestion_parse_error',
                'message': 'no labeled suggestions extracted',
                'parser_stage': 'labeled_lines_parse_failed',
                'stdout_path': str(stdout_path),
                'stderr_path': str(stderr_path),
                'original_preview': raw_output[:500],
                'normalized_preview': raw_output[:500],
                'exit_code': 1,
            }
            write_json(error_path, error_summary)
            error_summary_path = str(error_path)
            return 1

        payload = build_ranked_payload(spec, suggestions)
        write_json(result_path, payload)
        if OUTPUT.exists():
            shutil.copy2(OUTPUT, OUTPUT.with_suffix('.json.bak'))
            OUTPUT.unlink()
        OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        output_payload_path = str(OUTPUT)
        success = True
        exit_code = 0
        print(json.dumps({'run_id': run_id, 'output': str(OUTPUT), 'run_dir': str(run_dir)}, ensure_ascii=False))
        return 0

    except subprocess.TimeoutExpired:
        stdout_path.write_text('', encoding='utf-8')
        stderr_path.write_text('timeout', encoding='utf-8')
        error_summary = {
            'run_id': run_id,
            'status': 'fail',
            'error_type': 'timeout',
            'message': f'nanobot call exceeded {TIMEOUT_SECONDS} seconds',
            'stdout_path': str(stdout_path),
            'stderr_path': str(stderr_path),
            'exit_code': 1,
        }
        write_json(error_path, error_summary)
        error_summary_path = str(error_path)
        return 1
    except Exception as exc:
        tb = traceback.format_exc()
        stderr_path.write_text(tb, encoding='utf-8')
        error_summary = {
            'run_id': run_id,
            'status': 'fail',
            'error_type': 'runtime_error',
            'message': str(exc),
            'stdout_path': str(stdout_path),
            'stderr_path': str(stderr_path),
            'exit_code': 1,
        }
        write_json(error_path, error_summary)
        error_summary_path = str(error_path)
        return 1
    finally:
        ended_at = iso_now()
        duration_sec = (datetime.fromisoformat(ended_at) - datetime.fromisoformat(started_at)).total_seconds()
        meta = {
            'run_id': run_id,
            'started_at': started_at,
            'ended_at': ended_at,
            'duration_sec': duration_sec,
            'command': command,
            'exit_code': exit_code,
            'success': success,
            'output_payload_path': output_payload_path,
            'error_summary_path': error_summary_path,
        }
        write_json(meta_path, meta)
        release_lock()


if __name__ == '__main__':
    sys.exit(main())
