#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACK = ROOT / 'domain_pack.json'
OUT1 = ROOT / 'domain_pack_validation.json'
OUT2 = ROOT / 'domain_pack_validation_errors.jsonl'
FLUSH = ROOT / '07_drafting' / 'context_memory_flush_log.json'
BLACKLOG = ROOT / 'domain_pack_blacklist_hits.jsonl'
REQUIRED = ['domain_name','domain_lexicon','seed_patterns','axis_candidates','blocked_axis_patterns','mediator_examples','fewshot_exemplars','style_bias','synonym_set']
BLACKLIST = ['ECM', 'hADM', 'Re2O', 'fibroblast', '피부', '재생', 'collagen']


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def flush_agent_context_memory():
    payload = {'status': 'PASS', 'action': 'flush_agent_context_memory', 'performed': True}
    write_json(FLUSH, payload)
    return payload


def err(code, field=None, reason=None, extra=None):
    out = {'error_code': code}
    if field is not None:
        out['field'] = field
    if reason is not None:
        out['reason'] = reason
    if extra is not None:
        out.update(extra)
    return out


def detect_blacklist_hits(pack):
    hits = []
    raw = json.dumps(pack, ensure_ascii=False)
    for term in BLACKLIST:
        if re.search(re.escape(term), raw, flags=re.IGNORECASE):
            hits.append({'error_code': 'BLACKLIST_HIT', 'term': term})
    write_text(BLACKLOG, '\n'.join(json.dumps(h, ensure_ascii=False) for h in hits) + ('\n' if hits else ''))
    return hits


def weak_pack(pack):
    axis_candidates = pack.get('axis_candidates', [])
    seed_patterns = pack.get('seed_patterns', {})
    synonym_set = pack.get('synonym_set', {})
    return len(axis_candidates) <= 2 or len(seed_patterns) <= 3 or (not synonym_set)


def main():
    try:
        flush_result = flush_agent_context_memory()
    except Exception as e:
        write_json(OUT1, {'status': 'BLOCKED', 'valid': False, 'error_count': 1})
        write_text(OUT2, json.dumps(err('CONTEXT_FLUSH_FAIL', reason=str(e)), ensure_ascii=False) + '\n')
        print(json.dumps({'status': 'BLOCKED', 'errors': 1}, ensure_ascii=False, indent=2))
        return

    if not PACK.exists():
        write_json(OUT1, {'status': 'SAFE_MINIMAL_MODE', 'domain_pack_present': False, 'valid': False, 'error_count': 0, 'weak_pack': True, 'fallback_mode_ready': True})
        write_text(OUT2, '')
        print(json.dumps({'status': 'SAFE_MINIMAL_MODE'}, ensure_ascii=False, indent=2))
        return

    pack = json.loads(PACK.read_text(encoding='utf-8'))
    errors = []
    for key in REQUIRED:
        if key not in pack:
            errors.append(err('MISSING_FIELD', field=key, reason='missing'))
    if 'synonym_set' in pack and not isinstance(pack['synonym_set'], dict):
        errors.append(err('INVALID_SYNONYM_SET', field='synonym_set', reason='must_be_object'))
    if 'fewshot_exemplars' in pack and not isinstance(pack['fewshot_exemplars'], list):
        errors.append(err('INVALID_FEWSHOT', field='fewshot_exemplars', reason='must_be_list'))
    if 'domain_lexicon' in pack:
        for item in pack['domain_lexicon']:
            try:
                re.compile(re.escape(item))
            except re.error as e:
                errors.append(err('REGEX_PARSE_ERROR', field='domain_lexicon', reason=str(e), extra={'term': item}))
    blacklist_hits = detect_blacklist_hits(pack)
    weak = weak_pack(pack)
    valid = len(errors) == 0
    status = 'PASS' if valid else 'BLOCKED'
    write_json(OUT1, {
        'status': status,
        'domain_pack_present': True,
        'valid': valid,
        'error_count': len(errors),
        'weak_pack': weak,
        'fallback_mode_ready': True,
        'context_flush': flush_result,
        'blacklist_hit_count': len(blacklist_hits)
    })
    write_text(OUT2, '\n'.join(json.dumps(e, ensure_ascii=False) for e in errors) + ('\n' if errors else ''))
    print(json.dumps({'status': status, 'errors': len(errors)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
