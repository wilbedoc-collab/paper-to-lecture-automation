#!/usr/bin/env python3
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / '07_drafting' / 'lecture_script_deep_v1_sentence_cited.md'
HARVEST = ROOT / '03_harvest' / 'deduped_metadata.json'
OUT = ROOT / '07_drafting' / 'lecture_script_deep_v1_sentence_cited_with_references.md'


def extract_pmids(text: str):
    blocks = re.findall(r'\[PMID:\s*([^\]]+)\]', text)
    pmids = []
    for block in blocks:
        for part in block.split(','):
            m = re.search(r'(\d+)', part)
            if m:
                pmids.append(m.group(1))
    return list(dict.fromkeys(pmids))


def vancouver_like(rec):
    title = rec.get('Title', '').strip()
    year = rec.get('Year', '').strip()
    journal = rec.get('Journal', '').strip() if 'Journal' in rec else ''
    authors = rec.get('Authors', []) if isinstance(rec.get('Authors', []), list) else []
    author_str = ', '.join(authors[:6]) if authors else 'Unknown author'
    parts = [author_str + '.', title + '.']
    if journal:
        parts.append(journal + '.')
    if year:
        parts.append(year + '.')
    return ' '.join(parts)


def summarize_korean(rec):
    title = rec.get('Title', '')
    abstract = rec.get('Abstract', '')
    if abstract:
        first = abstract.split('\n')[0].strip()
        first = re.sub(r'\s+', ' ', first)
        return f"이 논문은 {title}와 관련된 핵심 배경 또는 결과를 다루며, 초록의 첫 부분 기준으로 '{first[:220]}'라는 내용을 포함합니다."
    return f"이 논문은 {title}와 관련된 핵심 배경 또는 결과를 다루는 문헌으로 수집되었습니다."


def main():
    text = SCRIPT.read_text(encoding='utf-8')
    pmids = extract_pmids(text)
    harvest = json.loads(HARVEST.read_text(encoding='utf-8'))
    index = {str(r.get('PMID', '')).strip(): r for r in harvest}

    appendix = ['\n---\n', '## References Appendix\n']
    for pmid in pmids:
        rec = index.get(pmid, {})
        title = rec.get('Title', 'Title not found')
        appendix.append(f"### PMID: {pmid}\n")
        appendix.append(f"- Full title: {title}\n")
        appendix.append(f"- Vancouver: {vancouver_like(rec)}\n")
        appendix.append(f"- 한글요약: {summarize_korean(rec)}\n")

    OUT.write_text(text + '\n' + '\n'.join(appendix), encoding='utf-8')
    print(json.dumps({'output': str(OUT), 'pmid_count': len(pmids)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
