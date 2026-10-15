import json,struct,sys,hashlib
from pathlib import Path
from soma import ROOT,load
from build import read_translations,DAT_IDS
tr=read_translations();_,s=load();rows=[]
def japanese(t):return any('ぁ'<=c<='ヿ' or '一'<=c<='鿿' for c in t)
for file in ['database_strings.json','dialogue.json']:
 rr=json.loads((ROOT/'work'/file).read_text(encoding='utf8'));relevant=[x for x in rr if japanese(x['ja'])];done=[x for x in relevant if x['ja'] in tr];rows.append({'file':rr[0]['file'],'japanese_slots':len(relevant),'translated':len(done),'remaining':len(relevant)-len(done),'remaining_characters':sum(len(x['ja']) for x in relevant if x['ja'] not in tr)})
for i in [203,204,205,206,207,208,209,*DAT_IDS]:
 b=bytes(s.files[i]);texts=[]
 if i<210:
  p=struct.unpack_from('<I',b,12)[0];texts=[p.decode('cp932') for p in b[p:].split(b'\0')]
 else:
  p=struct.unpack_from('<H',b,2)[0];n=struct.unpack_from('<H',b,p)[0];ptrs=set(struct.unpack_from('<'+'H'*n,b,p+2));texts=[b[o:b.index(0,o)].decode('cp932') for o in ptrs]
 relevant=[t for t in texts if japanese(t)];done=[t for t in relevant if t in tr];rows.append({'file':s.filenames.filenameOf(i),'japanese_slots':len(relevant),'translated':len(done),'remaining':len(relevant)-len(done),'remaining_characters':sum(len(t) for t in relevant if t not in tr)})
report={'status':'development_incomplete','dictionary_unique_sources':len(tr),'resources':rows,'pending_dialogue_unique':len({x['ja'] for x in json.loads((ROOT/'work/dialogue.json').read_text(encoding='utf8')) if japanese(x['ja']) and x['ja'] not in tr})}
from database import process
pack_records=[];process(bytes(s.files[4]),records=pack_records);relevant=[x['ja'] for x in pack_records if japanese(x['ja'])]
rows.append({'file':s.filenames.filenameOf(4),'japanese_slots':len(relevant),'translated':sum(t in tr for t in relevant),'remaining':sum(t not in tr for t in relevant),'remaining_characters':sum(len(t) for t in relevant if t not in tr)})
report['status']='translation_complete' if all(x['remaining']==0 for x in rows) else 'development_incomplete'
from code_ui import records as code_ui_records
for region in sorted({x['region'] for x in code_ui_records()}):
 rr=[x for x in code_ui_records() if x['region']==region];rows.append({'file':'code/'+region,'japanese_slots':len(rr),'translated':sum(not japanese(x['ko']) for x in rr),'remaining':sum(japanese(x['ko']) for x in rr),'remaining_characters':0})
report['status']='translation_complete' if all(x['remaining']==0 for x in rows) else 'development_incomplete'
(ROOT/'work/coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('\n'.join(str(x) for x in rows));print('dictionary',len(tr))
