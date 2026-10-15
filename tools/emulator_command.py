"""UTF-8 JSON 명령 파일을 헤드리스 코어에 전달."""
import sys,json,urllib.request
from pathlib import Path
config=json.loads(Path('work/runtime/server.json').read_text(encoding='utf8'))
data=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else b'{}'
endpoint='/close' if '--close' in sys.argv else '/cmd'
req=urllib.request.Request(f"http://127.0.0.1:{config['port']}"+endpoint,data=data,headers={'Content-Type':'application/json'})
print(urllib.request.urlopen(req,timeout=1200).read().decode())
