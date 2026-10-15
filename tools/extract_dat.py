"""Extract every menu DAT pointer, including the first entry missed by raw scans."""
import struct,json
from soma import ROOT,load
from build import DAT_IDS
if __name__=='__main__':
 _,s=load();rows=[]
 for i in DAT_IDS:
  b=bytes(s.files[i]);block=struct.unpack_from('<H',b,2)[0];n=struct.unpack_from('<H',b,block)[0]
  ptrs=set(struct.unpack_from('<'+'H'*n,b,block+2))
  for off in sorted(ptrs):
   rows.append({'id':f'{i}:{off:x}','file':s.filenames.filenameOf(i),'ja':b[off:b.index(0,off)].decode('cp932'),'offset':off})
 (ROOT/'work/dat_strings.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8');print(len(rows))
