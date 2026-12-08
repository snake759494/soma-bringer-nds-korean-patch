from pathlib import Path
import struct,json,hashlib,re
import ndspy.rom
from soma import ROOT,load,dad_decode,SOURCE_SHA256
from build import read_translations,encode,DAT_IDS
tr=read_translations();r,s=load();target=ROOT/'Soma Bringer (Korean).nds';rr=ndspy.rom.NintendoDSRom.fromFile(str(target));ss=ndspy.rom.NintendoDSRom(rr.files[8]);report=json.loads((ROOT/'work/build_report.json').read_text(encoding='utf8'));mapping={c:int(v,16) for c,v in json.loads((ROOT/'translation/encoding.json').read_text(encoding='utf8')).items()};checks=[]
def check(name,condition):
 checks.append({'name':name,'passed':bool(condition)});assert condition,name
check('원본 SHA-256',hashlib.sha256((ROOT/'Soma Bringer (Japan).nds').read_bytes()).hexdigest()==SOURCE_SHA256)
check('빌드 SHA-256',hashlib.sha256(target.read_bytes()).hexdigest()==report['output_sha256'])
allowed={x['id'] for x in report['resources'] if x['translated']}|{517}
check('수정 범위 밖 내부 파일 547개 비교',all(s.files[i]==ss.files[i] for i in range(547) if i not in allowed))
from code_ui import records as code_ui_records
code_records=code_ui_records();code_regions={}
for item in code_records:code_regions.setdefault(item['region'],[]).append(item)
for i in range(8):
 expected=bytearray(r.files[i])
 for item in code_regions.get('overlay'+str(i),[]):
  at=int(item['offset'],16);a=item['ja'].encode('cp932');b=encode(item['ko'],mapping);assert bytes(expected[at:at+len(a)+1])==a+b'\0' and len(b)<=len(a);expected[at:at+len(a)]=b+bytes(len(a)-len(b))
 check(f'외부 오버레이 {i} 고정 슬롯·나머지 전체 바이트',bytes(rr.files[i])==bytes(expected))
check('오버레이 로드 주소·메타데이터 유지',r.arm9OverlayTable==rr.arm9OverlayTable)
check('저장 알림 네이티브 글자 폭·진행 화살표 여백',all(sum(12 if '\uac00'<=c<='\ud7a3' else 6 for c in x['ko'])<=104 for x in code_records if x['ja'].startswith('セーブ')))
check('외부 ARM9 크기 유지',len(r.arm9)==len(rr.arm9))
from ndspy._common import crc16
check('NDS 배너 한글 제목과 CRC',all(bytes(rr.iconBanner[0x240+i*256:0x340+i*256]).decode('utf-16le').strip('\0')=='소마 브링거\nNintendo' for i in range(6)) and struct.unpack_from('<H',rr.iconBanner,2)[0]==crc16(rr.iconBanner[0x20:0x840]))
arm_allowed=set()
for line in (ROOT/'translation/system.tsv').read_text(encoding='utf-8-sig').splitlines():
 source=line.split('\t')[0].replace('\\n','\n');raw=source.encode('cp932');off=bytes(r.arm9).find(raw+b'\0');check('ARM9 고정 슬롯 '+str(off),off>=0 and bytes(rr.arm9[off:off+len(raw)])==encode(tr[source],mapping)+bytes(len(raw)-len(encode(tr[source],mapping))))
 arm_allowed.update(range(off,off+len(raw)))
for item in code_regions['arm9']:
 at=int(item['offset'],16);a=item['ja'].encode('cp932');b=encode(item['ko'],mapping);check('ARM9 추가 UI '+item['offset'],bytes(r.arm9[at:at+len(a)+1])==a+b'\0' and bytes(rr.arm9[at:at+len(a)])==b+bytes(len(a)-len(b)));arm_allowed.update(range(at,at+len(a)))
check('ARM9 고정 슬롯 밖 명령·데이터 유지',all(a==b or i in arm_allowed for i,(a,b) in enumerate(zip(r.arm9,rr.arm9))))
for i in [203,204,205,206,207,208,209]:
 a,b=bytes(s.files[i]),bytes(ss.files[i]);p=struct.unpack_from('<I',a,12)[0];check(f'DB {i} 참조표 유지',a[:p]==b[:p]);aa=a[p:].split(b'\0');bb=b[p:].split(b'\0');expected=[encode(tr[x.decode('cp932')],mapping) if x.decode('cp932') in tr else x for x in aa];expected=b'\0'.join(expected).rstrip(b'\0');check(f'DB {i} 문자열 풀',b[p:].rstrip(b'\0')==expected)
for i in DAT_IDS:
 a,b=bytes(s.files[i]),bytes(ss.files[i]);block=struct.unpack_from('<H',a,2)[0];n=struct.unpack_from('<H',a,block)[0];check(f'DAT {i} 항목 수 유지',struct.unpack_from('<H',b,block)[0]==n)
 good=True
 for k in range(n):
  ao=struct.unpack_from('<H',a,block+2+2*k)[0];bo=struct.unpack_from('<H',b,block+2+2*k)[0];text=a[ao:a.index(0,ao)].decode('cp932');expected=encode(tr[text],mapping) if text in tr else text.encode('cp932');good&=b[bo:b.index(0,bo)]==expected
 check(f'DAT {i} 전 포인터·문자열',good)
from database import validate as validate_database
from script import index_entries
count,_=validate_database(dad_decode(s.files[8]),dad_decode(ss.files[8]),tr,lambda text:encode(text,mapping))
check('데이터베이스 전 문자열·수치·ID 필드',count>0)
pack_count,_=validate_database(bytes(s.files[4]),bytes(ss.files[4]),tr,lambda text:encode(text,mapping))
check('보조 PACK 전 문자열·수치·ID 필드',pack_count>0)
from graphics import rebuild as rebuild_graphics
expected_graphics,_=rebuild_graphics(s,False)
check('타이틀·영상 넘김 그림 글자 읽기 복원',all(ss.files[i]==b for i,b in expected_graphics.items()))
from model_text import archive_entries,image_text
specs=json.loads((ROOT/'translation/graphics.json').read_text(encoding='utf8'))
old_models=archive_entries(s.files[86],s.files[87]);new_models=archive_entries(ss.files[86],ss.files[87]);check('모델 아카이브 2266항목 수와 ID 유지',len(old_models)==len(new_models)==2266 and [x[0] for x in old_models]==[x[0] for x in new_models])
for i,((_,a),(_,b)) in enumerate(zip(old_models,new_models)):
 if str(i) not in specs:assert a==b
 else:
  aa=dad_decode(a);bb=dad_decode(b);expected,_,records=image_text(aa,specs[str(i)],i);assert bb==expected
  permitted=set()
  for item in records:permitted.update(range(item['pixel_offset'],item['pixel_offset']+item['pixel_bytes']))
  assert len(aa)==len(bb) and all(x==y or k in permitted for k,(x,y) in enumerate(zip(aa,bb)))
check('그림 글자 텍스처 28개와 다른 모델·좌표·팔레트 보존',True)
database_fields=count
old_entries=index_entries(s.files[6]);new_entries=index_entries(ss.files[6]);old_offsets=sorted(x[1]*64 for x in old_entries);new_offsets=sorted(x[1]*64 for x in new_entries)
check('대사 스크립트 ID와 인덱스 개수',len(old_entries)==len(new_entries)==948 and [x[0] for x in old_entries]==[x[0] for x in new_entries])
fields=0;applied=report['resources'][-1]['translated'];good=True
for i,(oldoff,newoff) in enumerate(zip(old_offsets,new_offsets)):
 oldend=old_offsets[i+1] if i+1<len(old_offsets) else len(s.files[5]);newend=new_offsets[i+1] if i+1<len(new_offsets) else len(ss.files[5])
 a=bytes(s.files[5][oldoff:oldend]);b=bytes(ss.files[5][newoff:newend])
 if a[4:8] in (b'SB  ',b'CFSB'):
  at=struct.unpack_from('<I',a)[0]
  if at:
   assert a[:at]==b[:at],'bytecode prefix changed'
   n,_=validate_database(a[at:],b[at:],tr,lambda text:encode(text,mapping));fields+=n
  else:assert a==b
 else:assert a==b
check('전체 948개 스크립트 명령·대사 포인터·숫자 필드',True)
dialogue=json.loads((ROOT/'work/dialogue.json').read_text(encoding='utf8'));skipped=set()
def font_entries(data):
 n=struct.unpack_from('<H',data,8)[0];off=struct.unpack_from('<I',data,16)[0];return {struct.unpack_from('<H',data,off+i*4)[0]:(data[24+18*i:42+18*i],data[off+4*i+2:off+4*i+4]) for i in range(n)}
old=font_entries(dad_decode(s.files[517]));new=font_entries(dad_decode(ss.files[517]));check('원본 ASCII·가나·기호 글리프·메트릭 보존',all(new[c]==v for c,v in old.items() if c<0x889f));check('미사용 한자 글리프 제거(이슈 #1 메모리)',all(c not in new for c in old if c>=0x889f) and len(dad_decode(ss.files[517]))<=len(dad_decode(s.files[517]))+12288);check('폰트·DB 원본 수준 LZ 압축',len(ss.files[517])<len(dad_decode(ss.files[517])) and len(ss.files[8])<len(dad_decode(ss.files[8])));check('한글 코드 충돌 없음',len(set(mapping.values()))==len(mapping) and not set(mapping.values())&set(old));check('한글 글리프 누락 없음',all(code in new for code in mapping.values()))
def jptext(t):return any('ぁ'<=c<='ヿ' or '一'<=c<='鿿' for c in t)
for filename,label in [('dialogue.json','전체 대사'),('database_strings.json','데이터베이스'),('dat_strings.json','메뉴·용어집·상세 도움말')]:
 records=json.loads((ROOT/'work'/filename).read_text(encoding='utf8'));check(label+' 일본어 포함 슬롯 미번역 0',all(x['ja'] in tr for x in records if jptext(x['ja'])))
ui_complete=True
for i in range(203,210):
 raw=bytes(s.files[i]);pool=struct.unpack_from('<I',raw,12)[0]
 ui_complete &= all(t in tr for t in (x.decode('cp932') for x in raw[pool:].split(b'\0')) if jptext(t))
check('레이아웃 UI·이름 음절표 미번역 0',ui_complete)
from audit_remaining import audit
remaining_audit=audit()
check('실행부 독립 재탐색 미검토 후보 0',not remaining_audit['unreviewed'])
check('전체 번역 원고 일본어 문자 잔존 0',remaining_audit['translated_manuscript_japanese_remaining']==0)
from compact import descriptions,characters,width,PREFIX
from build import bdf_read
small_font=bdf_read(ROOT/'work/fonts/galmuri/Galmuri9.bdf')
check('캐릭터 생성 설명 34개 폭 120픽셀·7행 이내',len(descriptions())==34 and all(len(x['ko'].splitlines())<=7 and all(width(line,small_font)<=120 for line in x['ko'].splitlines()) for x in descriptions()))
check('갈무리9 전용 글리프와 좁은 문자 메트릭',all(mapping[PREFIX+c] in new and struct.unpack('<H',new[mapping[PREFIX+c]][1])[0]==0x9100|((small_font[ord('・' if c=='·' else c)][1]-1)<<4) for c in characters()))
from window_audit import run as audit_windows
window_report=audit_windows()
check('전체 창 유형별 문자열 슬롯 검사 완료',window_report['checked_slots']==13428 and not window_report['unresolved'])
window_index={x['id']:x['ja'] for name in ['texts.json','database_strings.json','dialogue.json','dat_strings.json'] for x in json.loads((ROOT/'work'/name).read_text(encoding='utf8'))}
check('폭·행 수 보정 원고 전부 빌드 적용',all(tr[window_index[item['id']]]==item['ko'] for item in json.loads((ROOT/'translation/window_layout.json').read_text(encoding='utf8'))))
from compact import texts as compact_texts
check('작은 글꼴의 제어 태그·서식 지정자 바이트 보존',all(all(token.encode('ascii') in encode(t,mapping) for token in re.findall(r'<[^>]*>|%(?:0?\d*)[ds]',t)) for t in compact_texts()))
report={'status':'translation_complete','checks':checks,'passed':len(checks),'dialogue_fields_checked':fields,'dialogue_fields_translated_including_repeated_names':applied,'database_fields_checked':database_fields,'database_japanese_untranslated':sum(x['ja'] not in tr and any('ぁ'<=c<='ヿ' or '一'<=c<='鿿' for c in x['ja']) for x in json.loads((ROOT/'work/database_strings.json').read_text(encoding='utf8'))),'dictionary_unique_sources':len(tr),'build_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'runtime_full_playthrough':False,'untranslated_dialogue_string_slots':sum((x['ja'] not in tr or x['id'] in skipped) and any('ぁ'<=c<='ヿ' or '一'<=c<='鿿' for c in x['ja']) for x in dialogue),'notes':['대사 번역 항목 수에는 반복되는 인물명이 포함됨','번역 완료와 전체 플레이 검증은 별도이며 전체 플레이·실기는 미검증']}
(ROOT/'work/verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False,indent=2))
