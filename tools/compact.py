"""캐릭터 생성 설명창 전용 갈무리9 문자. 본문 문자 배정과 분리한다."""
import json,re
from functools import lru_cache
from soma import ROOT

PREFIX='small:'

@lru_cache(maxsize=1)
def descriptions():
    p=ROOT/'translation/creation_layout.json'
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else []

@lru_cache(maxsize=1)
def texts():
    p=ROOT/'translation/window_layout.json'
    rows=json.loads(p.read_text(encoding='utf8')) if p.exists() else []
    return {x['ko'] for x in descriptions()}|{x['ko'] for x in rows if x['small']}

def characters():
    return sorted(set(''.join(re.sub('<[^>]*>','',t) for t in texts()))-{'\n','\r'})

def width(text,glyphs):
    return sum(glyphs[ord('・' if c=='·' else c)][1] for c in re.sub('<[^>]*>','',text))
