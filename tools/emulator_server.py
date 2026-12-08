"""사용자 입력을 가로채지 않는 로컬 헤드리스 검증 코어. /close로 반드시 종료."""
import sys,json,hashlib,time,shutil,tempfile,struct,os
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from desmume.emulator import DeSmuME
from desmume.controls import Keys,keymask
rom=Path(sys.argv[1]).resolve();sha=hashlib.sha256(rom.read_bytes()).hexdigest();out=Path('work/runtime').resolve();out.mkdir(exist_ok=True)
cache=Path(os.environ.get('SOMA_RUNTIME_CACHE',str(Path(tempfile.gettempdir())/('SomaKR_'+sha[:12]))));cache.mkdir(exist_ok=True);testrom=cache/'SomaKR.nds';shutil.copyfile(rom,testrom);assert hashlib.sha256(testrom.read_bytes()).hexdigest()==sha
restore_sha=None
if '--restore-save' in sys.argv:
 source_save=Path(sys.argv[sys.argv.index('--restore-save')+1]).resolve();restore_sha=hashlib.sha256(source_save.read_bytes()).hexdigest();shutil.copyfile(source_save,cache/'SomaKR.sav')
os.chdir(cache)
e=DeSmuME();e.volume_set(0);e.open(str(testrom))
if restore_sha is not None:
 assert e.backup.import_file(str(cache/'SomaKR.sav')),'배터리 저장 가져오기 실패'
 e.reset()
events=[];started=time.time();closed=False

def frames(n):
 for _ in range(n):e.cycle(with_joystick=False)

def action(a):
 if a.get('reset'):e.reset()
 if a.get('load_state'):e.savestate.load_file(str(out/a['load_state']))
 keys=a.get('keys','');mask=0
 for key in keys.split('+'):
  if key:mask|=keymask(getattr(Keys,'KEY_'+key.upper()))
 if mask:e.input.keypad_add_key(mask)
 if 'touch' in a:e.input.touch_set_pos(*a['touch'])
 frames(a.get('hold',2 if keys or 'touch' in a else 0))
 if mask:e.input.keypad_rm_key(mask)
 if 'touch' in a:e.input.touch_release()
 frames(a.get('wait',60))
 if a.get('shot'):e.screenshot().save(out/(a['shot']+'.png'))
 if a.get('save_state'):e.savestate.save_file(str(out/a['save_state']))
 if 'find32' in a:a['found']=[hex(x) for x in range(0x02000000,0x02400000,2) if e.memory.unsigned.read_long(x)==a['find32']][:200]
 if 'find16' in a:a['found']=[hex(x) for x in range(0x02000000,0x02400000,2) if e.memory.unsigned.read_short(x)==a['find16']][:400]
 for addr,val in a.get('poke16',[]):e.memory.write_short(int(addr,16),val)
 if 'peek' in a:a['peeked']={x:e.memory.unsigned.read_long(int(x,16)) for x in a['peek']}
 events.append(a)

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  global e,closed
  try:
   body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or '{}')
   if self.path=='/close':
    assert e.backup.export_file(str(cache/'SomaKR.sav')),'배터리 저장 내보내기 실패'
    e.destroy();closed=True
    saves=[{'name':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in cache.glob('*.sav')]
    for p in cache.glob('*.sav'):shutil.copyfile(p,out/'final_battery.sav')
    report={'sha256':sha,'rom':rom.name,'cold_boot':True,'emulator':'py-desmume / DeSmuME 0.9.12','background':True,'native_window_created':False,'global_input_used':False,'input_method':'internal keypad/touch API','process_closed':True,'events':events,'save_files':saves,'restored_save_sha256':restore_sha,'seconds':time.time()-started}
    (out/'final_run.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    response={'closed':True,'saves':saves}
   else:
    for a in body.get('batch',[body]):action(a)
    response={'ok':True,'results':[x for x in body.get('batch',[body]) if 'found' in x or 'peeked' in x],'events':len(events),'sha256':sha,'saves':[p.name for p in cache.glob('*.dsv')]}
   data=json.dumps(response).encode();self.send_response(200);self.end_headers();self.wfile.write(data)
  except Exception as ex:
   self.send_response(500);self.end_headers();self.wfile.write(repr(ex).encode())

server=HTTPServer(('127.0.0.1',0),Handler);(out/'server.json').write_text(json.dumps({'port':server.server_port,'sha256':sha,'cache':str(cache)},ensure_ascii=False),encoding='utf8');print('ready',server.server_port,flush=True)
try:
 while not closed:server.handle_request()
finally:
 if not closed:e.destroy()
 server.server_close()
 # 에뮬레이터 전용 임시 ROM·저장 사본만 정리한다.
 os.chdir(rom.parent)
 if 'SOMA_RUNTIME_CACHE' not in os.environ:
  for p in cache.iterdir():
   assert p.resolve().parent==cache.resolve()
   if p.is_file() and p.name.lower().startswith('somakr.'):
    try:p.unlink()
    except PermissionError:pass
  if not any(cache.iterdir()):cache.rmdir()
