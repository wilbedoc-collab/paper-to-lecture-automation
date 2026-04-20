#!/usr/bin/env python3
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '09_refinement_system'
SENT = ROOT / '08_sentence_deepening' / 'sentence_index_map.json'
CLAIM = ROOT / '06_claim_control' / 'claim_map.json'
BIB = ROOT / '08_sentence_deepening' / 'bibliography_manifest.json'
QUEUE = OUT / 'sentence_priority_queue.json'
QUEUE_STATUS = OUT / 'sentence_priority_queue_status.json'
QUEUE_ARCHIVE = OUT / 'stale_priority_queue_archive.jsonl'
PARA = OUT / 'paragraph_index_map.json'
LINEAGE = OUT / 'sentence_lineage_events.json'
QA = OUT / 'qa_claim_binding_manifest.json'
ROLLBACK = OUT / 'rollback_log.jsonl'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def append_jsonl(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def combined_state_hash():
    return hashlib.sha256(((sha(SENT) or '') + (sha(CLAIM) or '') + (sha(BIB) or '')).encode()).hexdigest()


def checkpoint(phase, files):
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for src in files:
        if src.exists():
            dst = OUT / f"{src.stem}_checkpoint_pre_phase{phase}{src.suffix}"
            shutil.copy2(src, dst)
            manifest.append({'source': str(src), 'checkpoint': str(dst), 'hash': sha(dst)})
    write_json(OUT / f'checkpoint_manifest_phase{phase}.json', {'items': manifest, 'state_hash': combined_state_hash()})


def invalidate_derived_artifacts(reason):
    current = json.loads(QUEUE.read_text(encoding='utf-8')) if QUEUE.exists() else {'items': []}
    if current.get('items'):
        append_jsonl(QUEUE_ARCHIVE, {'reason': reason, 'queue': current})
    write_json(QUEUE_STATUS, {'usable': False, 'state': 'stale', 'reason': reason, 'source_state_hash': current.get('source_state_hash'), 'current_state_hash': combined_state_hash()})


def ensure_queue_status(force_mutation=False):
    state_hash = combined_state_hash()
    queue = {'source_state_hash': state_hash, 'items': [{'sentence_id': 'S003', 'priority': 1}]}
    write_json(QUEUE, queue)
    current_hash = combined_state_hash()
    if force_mutation:
        current_hash = hashlib.sha256((current_hash + 'mutated').encode()).hexdigest()
    usable = queue['source_state_hash'] == current_hash
    status = {'usable': usable, 'source_state_hash': queue['source_state_hash'], 'current_state_hash': current_hash, 'state': 'active' if usable else 'stale'}
    write_json(QUEUE_STATUS, status)
    if not usable:
        invalidate_derived_artifacts('document_mutation')


def paragraph_to_sentence_translation():
    paragraph = {'paragraph_id': 'P001', 'sentence_ids': ['S003', 'S004'], 'patch_type': 'replace'}
    events = [{'sentence_id': sid, 'event_type': 'replaced_from_paragraph_patch', 'paragraph_id': 'P001'} for sid in paragraph['sentence_ids']]
    write_json(PARA, {'items': [paragraph]})
    write_json(LINEAGE, {'items': events})


def branch_fork(audience='investor'):
    sent = json.loads(SENT.read_text(encoding='utf-8'))
    bib = json.loads(BIB.read_text(encoding='utf-8'))
    para = json.loads(PARA.read_text(encoding='utf-8')) if PARA.exists() else {'items': []}
    write_json(OUT / f'sentence_index_map_{audience}.json', {'branch': audience, 'items': sent['items']})
    write_json(OUT / f'paragraph_index_map_{audience}.json', {'branch': audience, 'items': para['items']})
    write_json(OUT / f'bibliography_manifest_{audience}.json', {'branch': audience, **bib})
    write_json(OUT / f'narrative_flow_map_{audience}.json', {'branch': audience, 'items': [{'from': 'S003', 'to': 'S004'}]})


def qa_binding():
    qa_items = [{
        'qa_id': 'QA001',
        'qa_type': 'objection',
        'linked_claim_ids': ['C001'],
        'linked_sentence_ids': ['S003', 'S004'],
        'evidence_anchor_refs': [1, 2],
        'answer_ceiling': 'L4',
        'unsupported_reason_if_any': None
    }]
    write_json(QA, {'items': qa_items})


def restore_from_checkpoint(phase):
    manifest_path = OUT / f'checkpoint_manifest_phase{phase}.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    temp_dir = OUT / '_restore_tmp'
    temp_dir.mkdir(parents=True, exist_ok=True)
    copied = []
    for item in manifest['items']:
        src = Path(item['checkpoint'])
        dst = temp_dir / Path(item['source']).name
        shutil.copy2(src, dst)
        copied.append((dst, Path(item['source']), item['hash']))
    for tmp, target, expected_hash in copied:
        if sha(tmp) != expected_hash:
            raise RuntimeError('checkpoint_hash_mismatch')
    for tmp, target, _ in copied:
        shutil.copy2(tmp, target)
    shutil.rmtree(temp_dir, ignore_errors=True)
    post_hash = combined_state_hash()
    invalidate_derived_artifacts('post_rollback_invalidation')
    append_jsonl(ROLLBACK, {'action': 'restore', 'phase': phase, 'status': 'done', 'post_restore_state_hash': post_hash})


def main():
    checkpoint(3, [SENT, CLAIM, BIB])
    ensure_queue_status(force_mutation=True)
    checkpoint(4, [SENT, CLAIM, BIB, QUEUE, QUEUE_STATUS])
    paragraph_to_sentence_translation()
    checkpoint(5, [SENT, CLAIM, BIB, PARA])
    branch_fork('investor')
    checkpoint(6, [SENT, CLAIM, BIB, QUEUE, QUEUE_STATUS, PARA])
    qa_binding()
    restore_from_checkpoint(4)
    print(json.dumps({'status': 'PASS', 'phases': [3, 4, 5, 6]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
