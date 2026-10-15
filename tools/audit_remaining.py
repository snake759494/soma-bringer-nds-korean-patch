"""등록 목록과 독립적으로 실행부의 일본어 문자열을 재탐색한다."""
import hashlib,json,re
import ndspy.rom
from soma import ROOT,load
from build import read_translations,encode
from code_ui import records

def audit():
    original,_=load()
    target=ndspy.rom.NintendoDSRom.fromFile(str(ROOT/'Soma Bringer (Korean).nds'))
    mapping={c:int(v,16) for c,v in json.loads((ROOT/'translation/encoding.json').read_text(encoding='utf8')).items()}
    tr=read_translations();known=[]
    for x in records():known.append((x['region'],int(x['offset'],16),x['ja'],x['ko']))
    for line in (ROOT/'translation/system.tsv').read_text(encoding='utf-8-sig').splitlines():
        source=line.split('\t')[0].replace('\\n','\n');offset=bytes(original.arm9).index(source.encode('cp932')+b'\0')
        known.append(('arm9',offset,source,tr[source]))
    regions=[('arm9',bytes(original.arm9),bytes(target.arm9))]+[(f'overlay{i}',bytes(original.files[i]),bytes(target.files[i])) for i in range(8)]
    spans=rb'(?:(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc])|[\x09\x0a\x0d\x20-\x7e\xa1-\xdf]){2,}\x00'
    found=[];unreviewed=[]
    for region,src,dst in regions:
        for m in re.finditer(spans,src):
            try:text=m.group()[:-1].decode('cp932')
            except UnicodeDecodeError:continue
            # 중점 등 공통 기호와 기계어의 우연한 CP932 해석은 문장으로 세지 않는다.
            if not re.search('[ぁ-ゖァ-ヺー]{2,}',text):continue
            if region=='arm9' and not 0xb8500<=m.start()<0xbff00:continue
            matches=[x for x in known if x[0]==region and x[1]<=m.start() and m.end()<=x[1]+len(x[2].encode('cp932'))+1]
            if matches:
                _,off,ja,ko=matches[0];raw=ja.encode('cp932');expected=encode(ko,mapping)+bytes(len(raw)-len(encode(ko,mapping)))
                assert dst[off:off+len(raw)]==expected,(region,hex(off),ja)
                status='translated_verified'
            elif re.search(r'-\s*[A-Za-z_][A-Za-z_0-9@]*(?:::|\(|\s*$)',text) or (region=='arm9' and m.start()==0xbe612):
                assert src[m.start():m.end()]==dst[m.start():m.end()]
                status='developer_diagnostic_preserved'
            else:
                # 레코드에 포함된 문장이 후보의 접두 바이너리 뒤에서 시작할 수도 있다.
                overlaps=[x for x in known if x[0]==region and m.start()<=x[1]<m.end()]
                if overlaps:status='translated_verified_with_binary_prefix'
                elif region=='overlay3' and m.start()==0x99ee:
                    # Thumb 실행 명령 영역의 우연한 CP932 해석이며 UI 문자열이 아니다.
                    assert src[m.start():m.end()]==dst[m.start():m.end()]
                    status='instruction_bytes_false_positive'
                else:status='needs_review';unreviewed.append((region,hex(m.start()),text))
            found.append({'region':region,'offset':hex(m.start()),'source':text,'status':status})
    bad_targets=[(ja,ko) for ja,ko in tr.items() if re.search('[ぁ-ゖァ-ヺ一-鿿ｦ-ﾟ]',ko)]
    assert not bad_targets,bad_targets
    report={'rom_sha256':hashlib.sha256((ROOT/'Soma Bringer (Korean).nds').read_bytes()).hexdigest(),'code_candidates':found,'unreviewed':unreviewed,'translated_manuscript_japanese_remaining':len(bad_targets),'scope':'ARM9 문자열 영역과 오버레이 8개 및 전체 번역 원고','newly_fixed':[x for x in records() if x['offset'] in ['b85e0','be9aa']]}
    (ROOT/'work/remaining_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    assert not unreviewed,unreviewed
    print('실행부 후보',len(found),'미검토',len(unreviewed),'원고 일본어 잔존',len(bad_targets))
    return report

if __name__=='__main__':audit()
