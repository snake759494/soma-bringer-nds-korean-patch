"""추출 문자열 전체를 표시 용도별로 검사하고 창에 맞게 배치한다."""
import json,re,collections,hashlib
from pathlib import Path
from soma import ROOT

TOKEN=re.compile(r'<[^>]*>|%(?:0?\d*)[ds]|[^\r]')
def tokens(t):return TOKEN.findall(t)

def char_width(c,font,glyphs):
    if c in ['\n','<br>']:return 0
    if c.startswith('<i'):return 16
    if c.startswith('<'):return 0
    if c.endswith('s') and c.startswith('%'):return 120
    if c.endswith('d') and c.startswith('%'):return 28
    return glyphs[font].get(ord('・' if c=='·' else c),((0,0,0,0),12,[]))[1]

def widths(t,font,glyphs):
    out=[0]
    for c in tokens(t):
        if c in ['\n','<br>']:out.append(0)
        else:out[-1]+=char_width(c,font,glyphs)
    return out

def wrap(t,bound,font,glyphs):
    out=[];line=0
    for c in tokens(t):
        if c in ['\n','<br>']:out.append(c);line=0;continue
        w=char_width(c,font,glyphs)
        if line+w>bound and w:
            out.append('\n');line=0
        out.append(c);line+=w
    return ''.join(out)

def records():
    out={}
    from soma import load,dad_decode
    from database import process
    _,rom=load();database=[];process(dad_decode(rom.files[8]),records=database)
    metadata={x['id']:x for x in database}
    for name in ['dialogue.json','database_strings.json','dat_strings.json','texts.json']:
        for x in json.loads((ROOT/'work'/name).read_text(encoding='utf8')):
            if name=='texts.json' and x['id'].split(':')[0] not in ['4','203','204','205','206','207','208','209']:continue
            out.setdefault(x['id'],metadata.get(x['id'],x))
    return list(out.values())

def profile(x,tr,glyphs):
    source=x['ja'];t=tr[source];file=x['file'];sid=x['id'].split(':')[0]
    source_rows=len(widths(source,'normal',glyphs))
    if sid=='5':return 'dialogue',216,max(3,source_rows)
    if '/dic/' in file or '/tuto/' in file:return 'scroll_help',216,None
    if file.endswith(('questlog.dat','subquest.dat')):
        # 로그의 긴 본문은 스크롤 영역. 제목·목적은 별도 고정 행이다.
        if len(re.sub('<[^>]*>','',source))>18 or len(re.sub('<[^>]*>','',t))>24:return 'scroll_log',216,None
        return 'log_heading',216,max(1,source_rows)
    if sid=='8':
        top=x.get('path',[0])[0]
        if top in [6,7]:return 'map_label',216,1
        if top==29:return 'system_modal',208,max(3,source_rows)
        columns=x.get('string_columns',[])
        detail=top in [2,3,5,16] and 1 in columns or top==17 and 2 in columns
        if detail or '\n' in source or len(re.sub('<[^>]*>','',source))>18:
            return 'detail_panel',208,max(7,source_rows)
        return 'database_label',120,1
    if sid in ['203','204','205','206','207','208','209']:
        if '\n' in source:return 'layout_panel',216,max(3,source_rows)
        original=max(widths(source,'normal',glyphs))
        return 'layout_label',max(84,min(216,original)),1
    if file.endswith('menutxt.dat'):return 'menu_notice',216,max(7,source_rows)
    if file.endswith('soltxt.dat') and len(source)>18:return 'tactic_detail',216,3
    if sid=='4':return 'developer_auxiliary',216,max(3,source_rows)
    return 'menu_label',216,max(1,source_rows)

def run(write=False):
    from build import read_translations,bdf_read
    from compact import descriptions
    tr=read_translations(excluded=['window_layout.json'])
    glyphs={'normal':bdf_read(ROOT/'work/fonts/galmuri/Galmuri11.bdf'),'small':bdf_read(ROOT/'work/fonts/galmuri/Galmuri9.bdf')}
    creation={x['id'] for x in descriptions()};groups={};checked=[]
    manual={'203:b38':'<c2>[전송] 기능 제한','203:e61':'이전 화면으로','203:10f7':'출발 대기 중','203:11d9':'<c2>%s<c0> 창고에서 꺼냄'}
    for x in records():
        if x['ja'] not in tr:continue
        if x['id'] in creation:
            p,bound,rows='creation_panel',120,7
        else:p,bound,rows=profile(x,tr,glyphs)
        checked.append({'id':x['id'],'file':x['file'],'profile':p,'width':bound,'rows':rows})
        if x['id'] in creation:continue
        key=x['ja'];g=groups.setdefault(key,{'id':x['id'],'source_ids':[],'bound':bound,'rows':rows,'profiles':[]})
        g['source_ids'].append(x['id']);g['bound']=min(g['bound'],bound)
        if rows is not None:g['rows']=rows if g['rows'] is None else min(rows,g['rows'])
        g['profiles'].append(p)
    changes=[];unresolved=[]
    for source,g in groups.items():
        target=manual.get(g['id'],tr[source]);bound=g['bound'];limit=g['rows'];current=widths(target,'normal',glyphs)
        if g['id'] not in manual and max(current)<=bound and (limit is None or len(current)<=limit):continue
        small=limit is not None
        font='small' if small else 'normal'
        adjusted=wrap(target,bound,font,glyphs)
        if limit is not None and len(widths(adjusted,font,glyphs))>limit:
            # 원래 페이지 종료·색상 태그를 유지하며 기존 줄바꿈만 다시 배치한다.
            adjusted=wrap(target.replace('\r','').replace('\n',' '),bound,font,glyphs)
        ww=widths(adjusted,font,glyphs)
        if max(ww)>bound or limit is not None and len(ww)>limit:
            unresolved.append({'id':g['id'],'ko':target,'bound':bound,'limit':limit,'rows':len(ww)});continue
        assert re.sub(r'\s','',adjusted)==re.sub(r'\s','',target)
        changes.append({'id':g['id'],'source_ids':g['source_ids'],'ko':adjusted,'small':small,'width':bound,'rows':limit,'profiles':sorted(set(g['profiles']))})
    report={'checked_slots':len(checked),'profile_counts':dict(collections.Counter(x['profile'] for x in checked)),'checked':checked,'changed_unique':len(changes),'changed_slots':sum(len(x['source_ids']) for x in changes),'compact_unique':sum(x['small'] for x in changes),'unresolved':unresolved,'font_scaled':False,'dynamic_format_assumptions':{'%s':'120픽셀 예약, 실제 변수 길이는 별도 런타임 한계','%d':'28픽셀 예약'},'runtime_full_playthrough':False}
    (ROOT/'work/window_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    if write:
        assert not unresolved,unresolved
        (ROOT/'translation/window_layout.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf8')
    else:
        applied=json.loads((ROOT/'translation/window_layout.json').read_text(encoding='utf8'))
        assert applied==changes,'표시창 원고를 다시 생성해야 함'
    print({k:v for k,v in report.items() if k not in ['checked','unresolved']});print('미해결',unresolved)
    return report

if __name__=='__main__':
    import sys
    run('--write' in sys.argv)
