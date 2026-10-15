"""공식 갈무리 v2.40.4의 필요한 BDF만 내려받고 해시를 확인한다."""
from pathlib import Path
import urllib.request,zipfile,io,hashlib
ROOT=Path(__file__).resolve().parents[1]
EXPECTED={'Galmuri9.bdf': 'cc9b6d6f660d8391016be7691b3fc3f864bfa3b095f67bc5e830e9b03ce42162', 'Galmuri11.bdf': '98716d08aa5762e6ce440d5a757d107cb5d3f32a53861878be06c00aacc23304', 'Galmuri14.bdf': '316afc1e7b48abf3bbd261b572148610a5fcad9da8e96a7c9de7e910af973bf4', 'LICENSE.txt': '86a3ee9495f942f0243f18c103da9faca27adb88142613edb8bb852e56c892c1'}
url='https://github.com/quiple/galmuri/releases/download/v2.40.4/Galmuri-v2.40.4.zip'
z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url).read()))
out=ROOT/'work/fonts/galmuri';out.mkdir(parents=True,exist_ok=True)
for name,digest in EXPECTED.items():
 data=z.read(name);assert hashlib.sha256(data).hexdigest()==digest,name
 (out/name).write_bytes(data)
print('공식 갈무리 v2.40.4 확인 완료')
