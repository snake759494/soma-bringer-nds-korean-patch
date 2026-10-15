"""Windows 코어의 모듈 상대 저장 경로를 격리하는 임시 포터블 호스트."""
import sys,os,subprocess,tempfile,shutil,uuid,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];temp=Path(tempfile.gettempdir()).resolve();host=temp/('SomaKR_Host_'+uuid.uuid4().hex[:12]);host.mkdir()
assert host.resolve().parent==temp and host.name.startswith('SomaKR_Host_')
try:
 shutil.copyfile(sys.executable,host/'python.exe')
 for name in ['python313.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll']:
  src=Path(sys.base_prefix)/name
  if src.exists():shutil.copyfile(src,host/name)
 args=[str(host/'python.exe'),'-X','utf8',str(root/'tools/emulator_server.py'),*sys.argv[1:]]
 env=dict(os.environ,PYTHONHOME=sys.base_prefix,SOMA_RUNTIME_CACHE=str(host))
 proc=subprocess.Popen(args,cwd=root,env=env,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
 for line in proc.stdout:print(line,end='',flush=True)
 result=proc.wait()
 if result:raise SystemExit(result)
finally:
 for p in host.iterdir():
  assert p.resolve().parent==host.resolve()
  if p.is_file():
   for attempt in range(20):
    try:p.unlink();break
    except PermissionError:time.sleep(.1)
 if not any(host.iterdir()):host.rmdir()
