from pathlib import Path
import struct,re,json,sys
from soma import ROOT
b=(ROOT/'work/source/data/cf/scda.sd').read_bytes();rows={};blocks=[]
for m in re.finditer(b'DATE',b):
 p=m.start();kind,n,stride=struct.unpack_from('<IHH',b,p+4)
 if kind not in (0,2) or stride!=16 or not 0<n<4096:continue
 header=64 if kind==0 else 16;pool=header+n*stride;entries=[];valid=True
 for i in range(n):
  vals=struct.unpack_from('<IIII',b,p+header+i*stride)
  for col in (1,2):
   off=vals[col]
   if not pool<=off<65536 or p+off>=len(b):valid=False;break
   try:end=b.index(0,p+off);t=b[p+off:end].decode('cp932')
   except (ValueError,UnicodeDecodeError):valid=False;break
   if not all(ord(c)>=32 or c in '\n\r\t' for c in t):valid=False;break
   entries.append((p+off,p+header+i*stride+4*col,t))
  if not valid:break
 if not valid:continue
 blocks.append({'offset':p,'kind':kind,'count':n,'header':header})
 for off,ref,t in entries:
  if off not in rows:rows[off]={'id':f'5:{off:x}','file':'data/cf/scda.sd','offset':off,'bytes':len(t.encode('cp932')),'ja':t,'ko':'','refs':[]}
  rows[off]['refs'].append(ref)
r=sorted(rows.values(),key=lambda x:x['offset']);(ROOT/'work/dialogue.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');(ROOT/'work/dialogue_blocks.json').write_text(json.dumps(blocks,indent=2),encoding='utf8');print('tables',len(blocks),'strings',len(r),'characters',sum(len(x['ja']) for x in r));print('first',r[:3]);print('last',r[-3:])
