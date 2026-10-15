from pathlib import Path
import subprocess,json,hashlib
from soma import ROOT,SOURCE_SHA256
source=ROOT/'Soma Bringer (Japan).nds';target=ROOT/'Soma Bringer (Korean).nds';patch=ROOT/'Soma Bringer (Korean).xdelta';temp=ROOT/'work/reconstructed.nds';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==SOURCE_SHA256
args=['-e','-f','-0','-S','none','-A','-B','134217728','-s',str(source),str(target),str(patch)]
subprocess.run([str(ROOT/'xdelta.exe')]+args,check=True)
try:
 subprocess.run([str(ROOT/'xdelta.exe'),'-d','-f','-s',str(source),str(patch),str(temp)],check=True)
 match=sha(target)==sha(temp);assert match
 report={'status':'translation_complete','compression_level':0,'secondary_compression':'none','reconstruction_matches':match,'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in [source,target,patch]}}
 (ROOT/'work/xdelta_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');(ROOT/'SHA256SUMS.txt').write_text('\n'.join(v['sha256']+'  '+k for k,v in report['files'].items())+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False,indent=2))
finally:
 if temp.exists():temp.unlink()
