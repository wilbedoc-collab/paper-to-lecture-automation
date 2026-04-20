#!/usr/bin/env python3
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
QUERY_FILE = ROOT / '02_queries' / 'literature_query_pack.json'
OUT = ROOT / '03_harvest' / 'corpus_tiered.json'
RECOVERY = ROOT / '08_logs' / 'recovery_loop.json'


def fetch_json(url: str):
    with urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode('utf-8', 'ignore'))


def fetch_text(url: str):
    with urlopen(url, timeout=60) as r:
        return r.read().decode('utf-8', 'ignore')


def esearch(query: str, retmax: int = 8):
    url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi' + f'?db=pubmed&retmode=json&sort=relevance&retmax={retmax}&term={quote(query)}'
    return fetch_json(url)


def efetch(pmids):
    if not pmids:
        return []
    url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi' + f'?db=pubmed&retmode=xml&id={",".join(pmids)}'
    root = ET.fromstring(fetch_text(url))
    out = []
    for article in root.findall('.//PubmedArticle'):
        medline = article.find('MedlineCitation')
        art = medline.find('Article') if medline is not None else None
        if medline is None or art is None:
            continue
        pmid = (medline.findtext('PMID') or '').strip()
        title = ''.join(art.find('ArticleTitle').itertext()).strip() if art.find('ArticleTitle') is not None else ''
        abstract = ' '.join(''.join(node.itertext()).strip() for node in art.findall('.//Abstract/AbstractText')).strip()
        year = art.findtext('.//JournalIssue/PubDate/Year') or ''
        if not year:
            medline_date = art.findtext('.//JournalIssue/PubDate/MedlineDate') or ''
            m = re.search(r'(19|20)\d{2}', medline_date)
            year = m.group(0) if m else ''
        pub_types = [pt.text.strip() for pt in art.findall('.//PublicationTypeList/PublicationType') if pt.text]
        tier = 'Tier 1' if any(x in pub_types for x in ['Systematic Review', 'Meta-Analysis', 'Journal Article']) else 'Tier 2'
        out.append({'PMID': pmid, 'Title': title, 'Abstract': abstract, 'Year': year, 'tier': tier})
    return out


def main():
    qp = json.loads(QUERY_FILE.read_text(encoding='utf-8'))
    queries = qp.get('broad_queries', []) + qp.get('narrow_queries', [])
    rows = []
    actions = []
    for q in queries:
        ids = esearch(q, retmax=8).get('esearchresult', {}).get('idlist', [])
        rows.extend(efetch(ids))
        time.sleep(0.34)
    dedup = []
    seen = set()
    for r in rows:
        key = r.get('PMID') or r.get('Title')
        if key in seen:
            continue
        seen.add(key)
        dedup.append(r)
    tier12 = sum(1 for r in dedup if r['tier'] in ['Tier 1', 'Tier 2'])
    if tier12 < 10:
        actions.append({'action': 'broaden_queries', 'reason': 'Tier 1/2 signals too sparse', 'tier12_count': tier12})
    if len(dedup) > 10000:
        actions.append({'action': 'narrow_queries', 'reason': 'Corpus too dense', 'total_count': len(dedup)})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    RECOVERY.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dedup, ensure_ascii=False, indent=2), encoding='utf-8')
    RECOVERY.write_text(json.dumps(actions, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'corpus_count': len(dedup), 'tier12_count': tier12, 'recovery_actions': actions}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
