#!/usr/bin/env python3
import json
from pathlib import Path


def _apply_selection_policy(value, selection_policy=None):
    if selection_policy == 'top_1':
        if not isinstance(value, list):
            raise ValueError('CONTRACT_MISMATCH: top_1 requires list value')
        if len(value) == 0:
            raise ValueError('PAYLOAD_EMPTY: top_1 selection got empty list')
        return value[0]
    return value


def _validate_value_type(injection_key, value, value_type=None):
    if value_type == 'str' and isinstance(value, list):
        raise ValueError(f'CONTRACT_MISMATCH: {injection_key} expected str but got list')
    if value_type == 'list[str]' and not isinstance(value, list):
        raise ValueError(f'CONTRACT_MISMATCH: {injection_key} expected list but got non-list')
    return value


def resolve_handoff(manifest_path: str) -> dict:
    manifest_file = Path(manifest_path)
    manifest = json.loads(manifest_file.read_text(encoding='utf-8'))
    base = manifest_file.parent.parent
    payload = {}
    warnings = []
    for art in manifest.get('artifacts', []):
        if art.get('incomplete'):
            if art.get('required_for_downstream'):
                raise ValueError(f"required artifact incomplete: {art.get('artifact_id')}")
            warnings.append(f"optional incomplete artifact skipped: {art.get('artifact_id')}")
            continue
        key = art.get('downstream_injection_key')
        path = base / art['path']
        if art.get('required_for_downstream') and not path.exists():
            raise ValueError(f"required artifact missing: {path}")
        if not key:
            continue
        if art.get('artifact_type') == 'json' and path.exists():
            data = json.loads(path.read_text(encoding='utf-8'))
            if 'json_pointer' in art and art['json_pointer'] == '/claims':
                value = data.get('claims', [])
            elif 'json_pointer' in art and art['json_pointer'] == '/claims/0':
                claims = data.get('claims', [])
                value = claims[0] if claims else None
            elif 'field_map' in art:
                mapped = {}
                for out_key, src_key in art['field_map'].items():
                    mapped[out_key] = data.get(src_key.lstrip('/'))
                value = mapped
            else:
                value = str(path)
            value = _apply_selection_policy(value, art.get('selection_policy'))
            value = _validate_value_type(key, value, art.get('value_type'))
            if value is None and art.get('required_for_downstream'):
                raise ValueError(f'PAYLOAD_EMPTY: {art.get("artifact_id")} resolved to null')
            payload[key] = value
        else:
            payload[key] = str(path)
    return {'payload': payload, 'warnings': warnings}


if __name__ == '__main__':
    import sys
    print(json.dumps(resolve_handoff(sys.argv[1]), ensure_ascii=False, indent=2))
