"""ARM9와 비압축 오버레이의 고정 문자열 슬롯. 명령·주소·크기는 불변."""
import json,re
from soma import ROOT

def records():return json.loads((ROOT/'translation/code_ui.json').read_text(encoding='utf8'))

def patch(r,mapping,encoder):
    groups={}
    for item in records():groups.setdefault(item['region'],[]).append(item)
    for region,items in groups.items():
        original=bytes(r.arm9) if region=='arm9' else bytes(r.files[int(region[7:])]);data=bytearray(original)
        for item in items:
            off=int(item['offset'],16);source=item['ja'].encode('cp932');target=encoder(item['ko'],mapping)
            assert original[off:off+len(source)+1]==source+b'\0',(region,item)
            assert len(target)<=len(source),(item,len(source),len(target))
            assert re.findall('<[^>]*>',item['ja'])==re.findall('<[^>]*>',item['ko'])
            if item['ja'].startswith('セーブ'):
                width=sum(12 if '\uac00'<=c<='\ud7a3' else 6 for c in item['ko'])
                assert width<=104,('저장 알림 고정창·진행 화살표 여백',item,width)
            data[off:off+len(source)]=target+bytes(len(source)-len(target))
        assert len(original)==len(data)
        if region=='arm9':r.arm9=bytes(data)
        else:r.files[int(region[7:])]=bytes(data)
    return sum(len(v) for v in groups.values())
