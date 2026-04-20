#!/usr/bin/env python3
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
QUERY_SUPPORT = ROOT / '02_queries' / 'queries_support.json'
QUERY_COUNTER = ROOT / '02_queries' / 'queries_counter.json'
QUERY_COMPARISON = ROOT / '02_queries' / 'queries_comparison_core.json'
QUERY_PROXY = ROOT / '02_queries' / 'queries_proxy_support.json'
HARVEST = ROOT / '03_harvest'
RAW_SUPPORT = HARVEST / 'raw_metadata_support.json'
RAW_COUNTER = HARVEST / 'raw_metadata_counter.json'
RAW_COMPARISON = HARVEST / 'raw_metadata_comparison.json'
RAW_PROXY = HARVEST / 'raw_metadata_proxy.json'
DEDUP = HARVEST / 'deduped_metadata.json'
SUMMARY = HARVEST / 'harvest_summary.json'


def fetch_json(url: str):
    with urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode('utf-8', 'ignore'))


def fetch_text(url: str):
    with urlopen(url, timeout=60) as r:
        return r.read().decode('utf-8', 'ignore')


def esearch(query: str, retmax: int = 10):
    url = (
        'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi'
        f'?db=pubmed&retmode=json&sort=relevance&retmax={retmax}&term={quote(query)}'
    )
    return fetch_json(url)


def efetch(pmids):
    if not pmids:
        return []
    ids = ','.join(pmids)
    url = (
        'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'
        f'?db=pubmed&retmode=xml&id={ids}'
    )
    xml_text = fetch_text(url)
    root = ET.fromstring(xml_text)
    papers = []
    for article in root.findall('.//PubmedArticle'):
        medline = article.find('MedlineCitation')
        art = medline.find('Article') if medline is not None else None
        if medline is None or art is None:
            continue
        pmid = (medline.findtext('PMID') or '').strip()
        title = ''.join(art.find('ArticleTitle').itertext()).strip() if art.find('ArticleTitle') is not None else ''
        abstract_parts = []
        for node in art.findall('.//Abstract/AbstractText'):
            txt = ''.join(node.itertext()).strip()
            label = node.attrib.get('Label')
            if label:
                txt = f'{label}: {txt}'
            if txt:
                abstract_parts.append(txt)
        abstract = '\n'.join(abstract_parts).strip()
        year = art.findtext('.//JournalIssue/PubDate/Year') or ''
        if not year:
            medline_date = art.findtext('.//JournalIssue/PubDate/MedlineDate') or ''
            m = re.search(r'(19|20)\d{2}', medline_date)
            year = m.group(0) if m else ''
        papers.append({
            'PMID': pmid,
            'Title': title,
            'Abstract': abstract,
            'Year': year,
        })
    return papers


def dedup(records):
    seen = set()
    out = []
    for r in records:
        pmid = (r.get('PMID') or '').strip()
        key = pmid or ((r.get('Title') or '').strip().lower(), (r.get('Year') or '').strip())
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def load_queries(query_file: Path):
    if not query_file.exists():
        return []
    return json.loads(query_file.read_text(encoding='utf-8')).get('queries', [])


def harvest_queries(queries, provenance: str, retmax: int = 10):
    rows = []
    submitted_queries = []
    for q in queries:
        q = (q or '').strip()
        if not q:
            continue
        submitted_queries.append(q)
        ids = esearch(q, retmax).get('esearchresult', {}).get('idlist', [])
        papers = efetch(ids)
        for p in papers:
            p['provenance'] = provenance
            p['source_query'] = q
        rows.extend(papers)
        time.sleep(0.34)
    return rows, submitted_queries


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    support_queries = load_queries(QUERY_SUPPORT)
    counter_queries = load_queries(QUERY_COUNTER)
    comparison_queries = load_queries(QUERY_COMPARISON)
    proxy_queries = load_queries(QUERY_PROXY)

    support, support_submitted = harvest_queries(support_queries, 'support', retmax=8)
    counter, counter_submitted = harvest_queries(counter_queries, 'counter', retmax=8)
    comparison, comparison_submitted = harvest_queries(comparison_queries, 'comparison_core', retmax=8)
    proxy, proxy_submitted = harvest_queries(proxy_queries, 'proxy_support', retmax=8)

    all_submitted = support_submitted + counter_submitted + comparison_submitted + proxy_submitted
    deduped = dedup(support + counter + comparison + proxy)

    write_json(RAW_SUPPORT, support)
    write_json(RAW_COUNTER, counter)
    write_json(RAW_COMPARISON, comparison)
    write_json(RAW_PROXY, proxy)
    write_json(DEDUP, deduped)

    summary = {
        'support_queries_input_count': len(support_queries),
        'counter_queries_input_count': len(counter_queries),
        'comparison_queries_input_count': len(comparison_queries),
        'proxy_queries_input_count': len(proxy_queries),
        'total_queries_before_dedup': len(all_submitted),
        'total_queries_after_dedup': len(list(dict.fromkeys(all_submitted))),
        'submitted_query_samples': list(dict.fromkeys(all_submitted))[:3],
        'support_records': len(support),
        'counter_records': len(counter),
        'comparison_records': len(comparison),
        'proxy_records': len(proxy),
        'support_hit_count': len(support),
        'counter_hit_count': len(counter),
        'comparison_hit_count': len(comparison),
        'proxy_hit_count': len(proxy),
        'retrieved_count': len(support) + len(counter) + len(comparison) + len(proxy),
        'deduped_records': len(deduped)
    }
    write_json(SUMMARY, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
