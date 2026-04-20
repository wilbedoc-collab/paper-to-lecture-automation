#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INFILE = ROOT / '00_input' / 'input_payload_template.json'
OUTFILE = ROOT / '01_intake' / '01_주제맵.yaml'

FILLERS = ['현재', '알고싶어', '알고 싶어', '연관성에 대한', '연구 경향', '트렌드']


def make_display_title(question: str):
    title = question
    for f in FILLERS:
        title = title.replace(f, '')
    title = re.sub(r'\s+', ' ', title).strip(' ,')
    return title[:20] if len(title) > 20 else title


def main():
    payload = json.loads(INFILE.read_text(encoding='utf-8'))
    question = payload.get('question') or payload.get('topic') or ''
    display_title = make_display_title(question)
    canonical = question.strip()
    yaml_text = f"""original_user_query: \"{question}\"
display_title: \"{display_title}\"
canonical_topic: \"{canonical}\"
subthemes: []
related_concepts: []
exclusions: []
audience_goal: \"{payload.get('output_goal', '')}\"
"""
    OUTFILE.write_text(yaml_text, encoding='utf-8')
    print(yaml_text)


if __name__ == '__main__':
    main()
