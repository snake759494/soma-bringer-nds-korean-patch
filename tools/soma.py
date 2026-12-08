from pathlib import Path
import struct,json,re,hashlib,ndspy.rom
ROOT=Path(__file__).resolve().parents[1]
SOURCE_SHA256='db97954685e09b3814a5d048c4460779ecfee58a0389e62f59abc22f55cd171f'
def dad_decode(b):
 assert b[:4]==b'DAD\x01';size=struct.unpack_from('<I',b,4)[0];o=bytearray();p=8
 while len(o)<size:
  f=b[p];p+=1
  for k in range(8):
   if f>>k&1:o.append(b[p]);p+=1
   else:
    a,c=b[p:p+2];p+=2;d=(c&240)<<4|a;n=(c&15)+3
    assert 0<d<=len(o)
    for j in range(n):o.append(o[-d])
   if len(o)>=size:break
 assert len(o)==size
 return bytes(o)
def dad_encode(b):
 """Greedy LZ compression in the game's DAD format (1=literal, 0=12-bit distance/4-bit length).
 1.0.3까지는 리터럴만 저장해 로드 버퍼가 커졌다. 원본과 같은 압축을 사용해 메모리 점유를 줄인다."""
 b=bytes(b);out=bytearray(b'DAD\x01'+struct.pack('<I',len(b)));p=0;n=len(b);heads={}
 def insert(i):
  if i+3<=n:heads.setdefault(b[i:i+3],[]).append(i)
 while p<n:
  flagpos=len(out);out.append(0);flag=0
  for k in range(8):
   if p>=n:break
   best=0;bestd=0
   for j in reversed(heads.get(b[p:p+3],())):
    d=p-j
    if d>0xfff:break
    l=3
    while l<18 and p+l<n and b[j+l]==b[p+l]:l+=1
    if l>best:best,bestd=l,d
    if l==18:break
   if best>=3:
    out+=bytes([bestd&0xff,(bestd>>4)&0xf0|(best-3)])
    for i in range(p,p+best):insert(i)
    p+=best
   else:
    flag|=1<<k;out.append(b[p]);insert(p);p+=1
  out[flagpos]=flag
 return bytes(out)
def load():
 source=ROOT/'Soma Bringer (Japan).nds'
 assert hashlib.sha256(source.read_bytes()).hexdigest()==SOURCE_SHA256,'원본 ROM 해시 불일치'
 r=ndspy.rom.NintendoDSRom.fromFile(str(source));return r,ndspy.rom.NintendoDSRom(r.files[8])
if __name__=='__main__':
 r,s=load();out=ROOT/'work/source'; rows=[];manifest=[]
 for i,data in enumerate(s.files):
  name=s.filenames.filenameOf(i);d=bytes(data)
  if d[:4]==b'DAD\x01':d=dad_decode(d)
  if name.endswith(('.sd','.sh','.db','.dat','.dad')):
   p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
   manifest.append({'id':i,'path':name,'size':len(data),'decoded_size':len(d),'magic':d[:4].hex()})
   for m in re.finditer(rb'[^\x00]+',d):
    raw=m.group();
    try:t=raw.decode('cp932')
    except UnicodeDecodeError:continue
    if any('\u3040'<=c<='\u30ff' or '\u4e00'<=c<='\u9fff' for c in t) and all(ord(c)>=32 or c in '\r\n\t' for c in t):
     rows.append({'id':f'{i}:{m.start():x}','file':name,'offset':m.start(),'bytes':len(raw),'ja':t,'ko':''})
 (ROOT/'work/manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 (ROOT/'work/texts.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
 from collections import Counter
 print('ROM SHA256',hashlib.sha256((ROOT/'Soma Bringer (Japan).nds').read_bytes()).hexdigest());print('strings',len(rows),'chars',sum(len(x['ja']) for x in rows));print(Counter(x['file'] for x in rows));print('manifest',manifest)
