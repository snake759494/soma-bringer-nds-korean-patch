"""직접 번역 원고와 원본 리소스로 재현하는 한글패치 빌드."""
from pathlib import Path
import sys,struct,json,re,hashlib,collections
from soma import ROOT,load,dad_decode,dad_encode
DAT_IDS=[415,417,423,425,431,443,444,445,*range(446,461)]

def read_translations(excluded=()):
 out={}
 index={x['id']:x['ja'] for x in json.loads((ROOT/'work/texts.json').read_text(encoding='utf8'))}
 for name in ['database_strings.json','dialogue.json','dat_strings.json']:
  index.update({x['id']:x['ja'] for x in json.loads((ROOT/'work'/name).read_text(encoding='utf8'))})
 for p in sorted((ROOT/'translation').glob('*.tsv')):
  if p.name in excluded:continue
  for line in p.read_text(encoding='utf-8-sig').splitlines():
   if not line or line.startswith('#'):continue
   a,b=line.split('\t',1);a=index[a[1:]] if a.startswith('@') else a;a=a.replace('\\n','\n').replace('\\r','\r');b=b.replace('\\n','\n').replace('\\r','\r')
   a=a.replace('新たなアビリティ가','新たなアビリティが')
   assert a not in out or out[a]==b,(p,a)
   assert re.findall(r'<[^>]*>',a)==re.findall(r'<[^>]*>',b),(a,b,'tags')
   assert re.findall(r'%(?:0?\d*)[ds]',a)==re.findall(r'%(?:0?\d*)[ds]',b),(a,b,'format')
   out[a]=b
 from compact import descriptions
 for item in descriptions():
  source=index[item['id']];target=item['ko']
  assert re.findall(r'<[^>]*>',source)==re.findall(r'<[^>]*>',target),(item['id'],'compact tags')
  out[source]=target
 if 'window_layout.json' not in excluded:
  layout=ROOT/'translation/window_layout.json'
  for item in json.loads(layout.read_text(encoding='utf8')) if layout.exists() else []:
   source=index[item['id']];target=item['ko']
   assert re.findall(r'<[^>]*>',source)==re.findall(r'<[^>]*>',target),(item['id'],'window tags')
   assert re.findall(r'%(?:0?\d*)[ds]',source)==re.findall(r'%(?:0?\d*)[ds]',target),(item['id'],'window format')
   out[source]=target
 return out

def bdf_read(path):
 glyphs={};code=None;rows=None
 for line in path.read_text(encoding='utf8').splitlines():
  if line.startswith('ENCODING '):code=int(line.split()[1])
  elif line.startswith('DWIDTH '):adv=int(line.split()[1])
  elif line.startswith('BBX '):box=tuple(map(int,line.split()[1:]))
  elif line=='BITMAP':rows=[]
  elif line=='ENDCHAR':glyphs[code]=(box,adv,rows);rows=None
  elif rows is not None:rows.append(int(line,16))
 return glyphs

def font_build(original,translations):
 b=dad_decode(original);n,gs=struct.unpack_from('<HH',b,8);bitmap_off,table_off,table_size=struct.unpack_from('<III',b,12)
 assert gs==18 and table_size==n*4
 oldbitmap=b[bitmap_off:table_off];oldtable=b[table_off:table_off+table_size]
 glyphs=bdf_read(ROOT/'work/fonts/galmuri/Galmuri11.bdf')
 chars=sorted(set(''.join(translations.values())));chars=[c for c in chars if '\uac00'<=c<='\ud7a3']
 oldcodes={struct.unpack_from('<H',oldtable,i*4)[0] for i in range(n)}
 codes=[a*256+z for a in list(range(0x88,0xa0))+list(range(0xe0,0xeb)) for z in list(range(0x40,0x7f))+list(range(0x80,0xfd)) if a*256+z not in oldcodes]
 # 1.0.4: 번역 후 표시되지 않는 일본어 한자(SJIS 0x889F 이상) 글리프를 제거한다.
 # 폰트는 RAM에 상주하므로 한글 추가로 원본보다 38KB 커지면서 서 아델 사막 3처럼
 # 메모리를 많이 쓰는 맵 로딩이 멈췄다(GitHub 이슈 #1). 가나·기호·ASCII는 유지하고,
 # 한글 코드 배정은 원본 코드표 기준 그대로 두어 본문 인코딩이 바뀌지 않게 한다.
 keep=[i for i in range(n) if struct.unpack_from('<H',oldtable,i*4)[0]<0x889f]
 oldbitmap=b''.join(oldbitmap[i*18:(i+1)*18] for i in keep);oldtable=b''.join(oldtable[i*4:(i+1)*4] for i in keep);n=len(keep)
 assert len(chars)<=len(codes)
 fixed=ROOT/'translation/encoding.json'
 mapping={c:int(v,16) for c,v in json.loads(fixed.read_text(encoding='utf-8-sig')).items()} if fixed.exists() else {}
 available=iter(c for c in codes if c not in set(mapping.values()))
 for c in chars:
  if c not in mapping:mapping[c]=next(available)
 bits=bytearray(oldbitmap);table=bytearray(oldtable)
 for char,code in mapping.items():
  if char.startswith('small:'):continue
  box,adv,rows=glyphs[ord(char)];w,h,x,y=box
  assert w<=12 and h<=12 and x>=0 and x+w<=12,(char,box)
  cell=bytearray(18);bitwidth=((w+7)//8)*8
  for yy,row in enumerate(rows):
   for xx in range(w):
    if row>>(bitwidth-1-xx)&1:
     k=yy*12+xx+x;cell[k//8]|=1<<(k%8)
  bits.extend(cell);table.extend(struct.pack('<HH',code,0xb1b0))
 from compact import characters,PREFIX
 small=bdf_read(ROOT/'work/fonts/galmuri/Galmuri9.bdf')
 for char in characters():
  key=PREFIX+char
  if key not in mapping:mapping[key]=next(available)
  box,adv,rows=small[ord('・' if char=='·' else char)];w,h,x,y=box
  cell=bytearray(18);bitwidth=((w+7)//8)*8
  for yy,row in enumerate(rows):
   for xx in range(w):
    if row>>(bitwidth-1-xx)&1:
     k=(9-h-y+yy)*12+xx+x;assert 0<=k<144;cell[k//8]|=1<<(k%8)
  assert 1<=adv<=12
  bits.extend(cell);table.extend(struct.pack('<HH',mapping[key],0x9100|((adv-1)<<4)))
 chars=list(mapping)
 entries=sorted([(struct.unpack_from('<H',table,i*4)[0],bits[i*18:(i+1)*18],table[i*4:i*4+4]) for i in range(n+len(chars))])
 bits=bytearray(b''.join(x[1] for x in entries));table=bytearray(b''.join(x[2] for x in entries))
 total=n+len(chars);header=bytearray(b[:bitmap_off]);struct.pack_into('<H',header,8,total);struct.pack_into('<II',header,16,bitmap_off+len(bits),len(table))
 raw=bytes(header+bits+table);raw+=bytes((-len(raw))%512)
 packed=dad_encode(raw);assert dad_decode(packed)==raw
 return packed,mapping,{'original_glyphs':n,'added_glyphs':len(chars),'added_hangul_glyphs':sum(len(c)==1 and '\uac00'<=c<='\ud7a3' for c in chars),'compact_glyphs':sum(c.startswith('small:') for c in chars),'total_glyphs':total,'cell':[12,12],'ink':[11,11],'font':'Galmuri11 v2.40.4','scaled':False,'decoded_bytes':len(raw)}

def encode(t,mapping):
 from compact import texts,PREFIX
 small=t in texts()
 out=bytearray()
 units=re.findall(r'<[^>]*>|%(?:0?\d*)[ds]|[\s\S]',t) if small else t
 for c in units:
  if small and (c.startswith('<') and c.endswith('>') or re.fullmatch(r'%(?:0?\d*)[ds]',c)):
   out.extend(c.encode('cp932'));continue
  key=PREFIX+c if small and c not in '\r\n' else c
  if key in mapping:out.extend(struct.pack('>H',mapping[key]))
  else:out.extend(('・' if c=='·' else c).encode('cp932'))
 return bytes(out)

def patch_db(b,tr,mapping):
 pool=struct.unpack_from('<I',b,12)[0];parts=b[pool:].split(b'\0');out=[];changed=[]
 for raw in parts:
  try:t=raw.decode('cp932')
  except UnicodeDecodeError:out.append(raw);continue
  if t in tr:out.append(encode(tr[t],mapping));changed.append(t)
  else:out.append(raw)
 new=b[:pool]+b'\0'.join(out)
 new+=bytes((-len(new))%16)
 assert new[:pool]==b[:pool]
 return new,changed

def patch_dat(b,tr,mapping):
 _,block=struct.unpack_from('<HH',b);n=struct.unpack_from('<H',b,block)[0];pos=block+2
 if n==0:return b,[]
 ptrs=list(struct.unpack_from('<'+'H'*n,b,pos));first=min(ptrs)
 assert first>=pos+n*2 and max(ptrs)<len(b)
 prefix=bytearray(b[:first]);pool=bytearray();remap={};changed=[]
 for off in sorted(set(ptrs)):
  end=b.index(0,off);raw=b[off:end];t=raw.decode('cp932')
  if t in tr:raw=encode(tr[t],mapping);changed.append(t)
  remap[off]=first+len(pool);pool.extend(raw+b'\0')
  if (first+len(pool))%2:pool.append(0)
 assert len(prefix+pool)<65536
 for i,off in enumerate(ptrs):struct.pack_into('<H',prefix,pos+2*i,remap[off])
 new=bytes(prefix+pool);new+=bytes((-len(new))%512)
 return new,changed

def main():
 tr=read_translations();r,s=load()
 from code_ui import records as code_ui_records,patch as patch_code_ui
 font_text=dict(tr);font_text.update({f'__code_{i}':item['ko'] for i,item in enumerate(code_ui_records())})
 font,mapping,info=font_build(s.files[517],font_text);s.files[517]=font
 changed=[]
 from database import process as database_process
 pack_original=bytes(s.files[4]);pack_new,_,pack_count=database_process(pack_original,tr,lambda text:encode(text,mapping));s.files[4]=pack_new
 changed.append({'id':4,'file':s.filenames.filenameOf(4),'translated':pack_count,'source_bytes':len(pack_original),'output_bytes':len(pack_new)})
 db_original=dad_decode(s.files[8]);db_new,_,db_count=database_process(db_original,tr,lambda text:encode(text,mapping))
 s.files[8]=dad_encode(db_new)
 changed.append({'id':8,'file':s.filenames.filenameOf(8),'translated':db_count,'source_bytes':len(db_original),'output_bytes':len(db_new)})
 for i in [203,204,205,206,207,208,209,*DAT_IDS]:
  b=bytes(s.files[i]);new,items=(patch_db if i<210 else patch_dat)(b,tr,mapping)
  if items:s.files[i]=new
  changed.append({'id':i,'file':s.filenames.filenameOf(i),'translated':len(items),'source_bytes':len(b),'output_bytes':len(new)})
 from graphics import rebuild as rebuild_graphics
 graphic_files,graphic_records=rebuild_graphics(s)
 from model_text import rebuild as rebuild_model_text
 model_files,model_records=rebuild_model_text(s);graphic_files.update(model_files)
 for i,new in graphic_files.items():
  old=bytes(s.files[i]);s.files[i]=new;changed.append({'id':i,'file':s.filenames.filenameOf(i),'translated':1,'source_bytes':len(old),'output_bytes':len(new)})
 from script import rebuild as rebuild_script
 original_script_size=len(s.files[5]);old_header=bytes(s.files[6]);new_script,new_header,script_stats=rebuild_script(s.files[5],s.files[6],tr,lambda text:encode(text,mapping))
 s.files[5]=new_script;s.files[6]=new_header
 changed.append({'id':6,'file':s.filenames.filenameOf(6),'translated':int(new_header!=old_header),'source_bytes':len(new_header),'output_bytes':len(new_header)})
 changed.append({'id':5,'file':s.filenames.filenameOf(5),'source_bytes':original_script_size,'output_bytes':len(new_script),**script_stats})
 # Fixed ARM9 slots retain their original addresses and sizes.
 arm=bytearray(r.arm9)
 startup={
 'バックアップの読み込みに失敗しました':'저장 데이터를 읽지 못했습니다',
 'バックアップの書き込みに失敗しました':'저장 데이터를 쓰지 못했습니다',
 'バックアップメモリを初期化しました\n進めるには<ia>を押して下さい':'저장 메모리를 초기화했습니다\n계속하려면 <ia>를 누르세요',
 'システムデータが壊れているので<br>初期化しました':'시스템 데이터가 손상되어<br>초기화했습니다',
 'セーブデータ%dが壊れています':'저장 데이터 %d 손상',
 'セーブデータ%dを消去しました':'저장 데이터 %d 삭제',
 '電源を切ってカードを差し込み直してください':'전원을 끄고 카드를 다시 꽂아 주세요'}
 for a,c in startup.items():
  c=tr[a]
  if any(x not in mapping for x in c if '\uac00'<=x<='\ud7a3'):continue
  raw=a.encode('cp932');p=arm.find(raw+b'\0');assert p>=0
  data=encode(c,mapping);assert len(data)<=len(raw)
  arm[p:p+len(raw)]=data+bytes(len(raw)-len(data))
 r.arm9=arm;info['code_ui_slots']=patch_code_ui(r,mapping,encode);r.files[8]=s.save()
 from ndspy._common import crc16
 banner=bytearray(r.iconBanner);title='소마 브링거\nNintendo'.encode('utf-16le')
 for language in range(6):banner[0x240+language*256:0x340+language*256]=title+bytes(256-len(title))
 struct.pack_into('<H',banner,2,crc16(banner[0x20:0x840]));r.iconBanner=bytes(banner)
 target=ROOT/'Soma Bringer (Korean).nds';r.saveToFile(str(target))
 rr,ss=load();assert len(rr.arm9)==len(r.arm9)
 import ndspy.rom
 check=ndspy.rom.NintendoDSRom.fromFile(str(target));ci=ndspy.rom.NintendoDSRom(check.files[8]);assert len(ci.files)==547
 for i in range(547):assert ci.files[i]==s.files[i]
 info.update({'status':'translation_complete','translations_in_dictionary':len(tr),'resources':changed,'source_sha256':hashlib.sha256((ROOT/'Soma Bringer (Japan).nds').read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'output_bytes':target.stat().st_size,'readback_equal':True})
 (ROOT/'work/build_report.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8');(ROOT/'work/hangul_map.json').write_text(json.dumps({c:f'{v:04x}' for c,v in mapping.items()},ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(info,ensure_ascii=False,indent=2))
 fixed=ROOT/'translation/encoding.json';fixed.write_text(json.dumps({c:f'{v:04x}' for c,v in mapping.items()},ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()

