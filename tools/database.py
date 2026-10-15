"""PACK/DAPA/DATE schema-aware database strings; numeric fields remain byte-identical."""
import struct,json
from pathlib import Path
from soma import ROOT
SIZES={2:4,3:4,4:1,5:1,7:2,8:4,9:4}
STRINGS={2,9}
def process(b,translations=None,encoder=None,schema=None,base=0,path=(),records=None,decoder=None):
 b=bytes(b);magic=b[:4];records=[] if records is None else records;changed=0
 if magic in (b'PACK',b'DAPA'):
  n=struct.unpack_from('<I',b,8)[0];entries=[struct.unpack_from('<II',b,12+8*i) for i in range(n)];out=bytearray(b[:entries[0][0]])
  for i,(off,second) in enumerate(entries):
   end=off+second if magic==b'PACK' else (entries[i+1][0] if i+1<n else len(b))
   child,childschema,count=process(b[off:end],translations,encoder,schema,base+off,path+(i,),records,decoder)
   if childschema is not None:schema=childschema
   struct.pack_into('<II',out,12+8*i,len(out),len(child) if magic==b'PACK' else second);out.extend(child);changed+=count
  return (bytes(out) if changed else b),schema,changed
 if magic!=b'DATE':return b,None,0
 kind,n,stride=struct.unpack_from('<IHH',b,4)
 if kind==0:schema=list(b[13:13+b[12]])
 assert schema is not None and kind in (0,2),(path,kind)
 header=64 if kind==0 else 16;pool=header+n*stride;offsets=[];pos=0
 for typ in schema:
  if typ in STRINGS:offsets.append(pos)
  pos+=SIZES[typ]
 assert pos<=stride,(path,schema,pos,stride)
 refs={}
 for row in range(n):
  for col in offsets:
   ref=header+row*stride+col;off=struct.unpack_from('<I',b,ref)[0]
   if off==0:continue
   assert pool<=off<len(b),(path,row,col,off,pool,len(b))
   refs.setdefault(off,[]).append(ref)
 out=bytearray(b[:pool]);newpool=bytearray()
 for off in sorted(refs):
  end=b.index(0,off);raw=b[off:end];text=decoder(raw) if decoder else raw.decode('cp932')
  records.append({'id':f'8:{base+off:x}','file':'data/db/database.dad','offset':base+off,'bytes':len(raw),'ja':text,'ko':'','path':list(path),'refs':[base+r for r in refs[off]],'string_columns':sorted({offsets.index((r-header)%stride) for r in refs[off]})})
  if translations is not None and text in translations:raw=encoder(translations[text]);changed+=1
  newoff=len(out)+len(newpool)
  for ref in refs[off]:struct.pack_into('<I',out,ref,newoff)
  newpool.extend(raw+b'\0')
 if not changed:return b,schema,0
 out.extend(newpool);out.extend(bytes((-len(out))%16));return bytes(out),schema,changed

def extract():
 b=(ROOT/'work/source/data/db/database.dad').read_bytes();rows=[];process(b,records=rows);(ROOT/'work/database_strings.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8');print('slots',len(rows),'unique',len(set(x['ja'] for x in rows)),'chars',sum(len(x['ja']) for x in rows))

def validate(a,b,translations,encoder,schema=None):
 magic=a[:4];assert magic==b[:4];checked=0
 if magic in (b'PACK',b'DAPA'):
  assert a[:12]==b[:12];n=struct.unpack_from('<I',a,8)[0]
  ae=[struct.unpack_from('<II',a,12+8*i) for i in range(n)];be=[struct.unpack_from('<II',b,12+8*i) for i in range(n)]
  for i,((ao,az),(bo,bz)) in enumerate(zip(ae,be)):
   if magic==b'DAPA':assert az==bz
   ax=ao+az if magic==b'PACK' else ae[i+1][0] if i+1<n else len(a)
   bx=bo+bz if magic==b'PACK' else be[i+1][0] if i+1<n else len(b)
   count,new_schema=validate(a[ao:ax],b[bo:bx],translations,encoder,schema)
   if new_schema is not None:schema=new_schema
   checked+=count
  return checked,schema
 if magic!=b'DATE':assert a==b;return 0,None
 kind,n,stride=struct.unpack_from('<IHH',a,4)
 if kind==0:schema=list(a[13:13+a[12]])
 header=64 if kind==0 else 16;pool=header+n*stride;assert a[:header]==b[:header]
 aa=bytearray(a[header:pool]);bb=bytearray(b[header:pool]);col=0
 for typ in schema:
  if typ in STRINGS:
   for row in range(n):
    ref=header+stride*row+col;ao=struct.unpack_from('<I',a,ref)[0];bo=struct.unpack_from('<I',b,ref)[0]
    if not ao:assert not bo;continue
    old=a[ao:a.index(0,ao)];text=old.decode('cp932');expected=encoder(translations[text]) if text in translations else old
    assert b[bo:b.index(0,bo)]==expected,(text,ref)
    aa[row*stride+col:row*stride+col+4]=bytes(4);bb[row*stride+col:row*stride+col+4]=bytes(4);checked+=1
  col+=SIZES[typ]
 assert aa==bb,'numeric fields changed'
 return checked,schema
if __name__=='__main__':extract()
