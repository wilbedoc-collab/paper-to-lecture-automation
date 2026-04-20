#!/usr/bin/env python3
import json
from pathlib import Path


def validate_wrapper_result(result: dict) -> dict:
    errors = []
    produced = result.get('produced_artifacts', []) or []
    for p in produced:
        if not Path(p).exists():
            errors.append(f'missing produced_artifact: {p}')

    stdout_log = result.get('stdout_log_path') or result.get('logs', {}).get('stdout_log')
    stderr_log = result.get('stderr_log_path') or result.get('logs', {}).get('stderr_log')
    manifest_path = result.get('artifact_manifest_path')

    if stdout_log and not Path(stdout_log).exists():
        errors.append(f'missing stdout log: {stdout_log}')
    if stderr_log and not Path(stderr_log).exists():
        errors.append(f'missing stderr log: {stderr_log}')
    if not manifest_path or not Path(manifest_path).exists():
        errors.append('missing artifact manifest')
    else:
        manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
        manifest_paths = [str(Path(manifest_path).parent.parent / a['path']) for a in manifest.get('artifacts', [])]
        for p in produced:
            if p not in manifest_paths:
                errors.append(f'produced_artifact not declared in manifest: {p}')
        for a in manifest.get('artifacts', []):
            if a.get('required_for_downstream') and a.get('incomplete'):
                errors.append(f"required artifact incomplete: {a.get('artifact_id')}")

    return {
        'ok': len(errors) == 0,
        'errors': errors,
        'failure_code': None if not errors else 'CONTRACT_MISMATCH'
    }


if __name__ == '__main__':
    import sys
    payload = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    print(json.dumps(validate_wrapper_result(payload), ensure_ascii=False, indent=2))
