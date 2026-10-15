"""Rebuild indexed 64-byte script blocks without modifying bytecode prefixes."""
import struct,json
from soma import ROOT
from database import process

def index_entries(header):
 h=struct.unpack_from('<22H',header);count=h[0]+sum(h[2:12]);assert count==948
 return [struct.unpack_from('<HH',header,44+i*4) for i in range(count)]

def rebuild(data,header,translations,encoder):
 entries=index_entries(header);offsets=sorted(set(o*64 for _,o in entries));assert len(offsets)==len(entries)
 out=bytearray();mapping={};count=0;changedblocks=0
 for k,off in enumerate(offsets):
  end=offsets[k+1] if k+1<len(offsets) else len(data);old=bytes(data[off:end]);new=old;translated=0
  if old[4:8] in (b'SB  ',b'CFSB'):
   at=struct.unpack_from('<I',old)[0]
   if at:
    assert old[at:at+4] in (b'DAPA',b'DATE'),(hex(off),at,old[at:at+4])
    payload,_,translated=process(old[at:],translations,encoder)
    if translated:new=old[:at]+payload;new+=bytes((-len(new))%64)
  else:assert old[:4]==b'STAP',hex(off)
  mapping[off]=len(out);out.extend(new);count+=translated;changedblocks+=bool(translated)
 newheader=bytearray(header)
 for i,(identifier,units) in enumerate(entries):
  newunits=mapping[units*64]//64;assert newunits<65536
  struct.pack_into('<H',newheader,44+4*i+2,newunits)
 return bytes(out),bytes(newheader),{'translated':count,'scripts':len(offsets),'modified_scripts':changedblocks,'bytecode_prefixes_preserved':True,'skipped_for_size':[]}

if __name__=='__main__':
 from build import read_translations,encode,font_build
 from soma import load
 r,s=load();tr=read_translations();_,m,_=font_build(s.files[517],tr);data,header,stats=rebuild(s.files[5],s.files[6],tr,lambda t:encode(t,m));print(stats,len(data),len(s.files[5]));(ROOT/'work/script_rebuild_probe.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
