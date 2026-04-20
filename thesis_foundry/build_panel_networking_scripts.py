#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '12_lecture_composition_master'
FILE = OUT / 'ice_breaking_and_peer_discussion_points.json'

def write_json(path,obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    items = [
        {'scenario_id':'SC001','audience_type':'peer_panel','opening_line':'오늘 제 질문은 주름을 얼마나 채울 것인가가 아니라, 잃어버린 조직 질서를 어떻게 다시 제안할 것인가입니다.','peer_discussion_hook':'ECM 기반 접근을 단순 filler axis 밖에서 다시 볼 필요가 있지 않을까요?','safe_claim_anchor':['C001'],'followup_question':'구조 보존성과 실제 임상 결과를 어떻게 연결해 검증할 수 있을까요?','boundary_note':'임상적 우월성 직접 입증으로 확대하지 않는다.'}
    ]
    write_json(FILE, {'items':items})
    print(json.dumps({'status':'PASS','items':len(items)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
