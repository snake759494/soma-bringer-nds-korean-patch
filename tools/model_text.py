"""MOPA/MPPA 내부 A5I3 그림 글자와 2266항목 모델 아카이브 재구성."""
import struct,json,hashlib
from PIL import Image,ImageDraw
from ndspy.texture import _readTEX0
from soma import ROOT,dad_decode,dad_encode
from graphics import glyph_mask

def archive_entries(fat,img):
    n=struct.unpack_from('<I',fat)[0];items=[]
    for j in range(n):
        rid,lo,size=struct.unpack_from('<IHH',fat,32+j*8)
        off=(lo+(size&3)*65536)*512;length=(size&~3)*8
        assert off+length<=len(img)
        items.append((rid,bytes(img[off:off+length])))
    return items

def view_a5(data,w,h,pal):
    colors=struct.unpack('<'+'H'*(len(pal)//2),pal);im=Image.new('RGBA',(w,h))
    im.putdata([(*tuple(((colors[v&7]>>sh)&31)*255//31 for sh in (0,5,10)),(v>>3)*255//31) for v in data])
    return im

def image_text(raw,items,index):
    p=raw.index(b'TEX0');txblock=raw[p:];parsed=_readTEX0(txblock);textures=parsed['textures'];assert len(textures)==len(items)
    po=struct.unpack_from('<I',txblock,56)[0];plen=struct.unpack_from('<H',txblock,48)[0]*8;pal=txblock[po:po+plen]
    result=bytearray(raw);proof=[];records=[]
    for k,((name,t),item) in enumerate(zip(textures,items)):
        assert int(t.format)==6 and t.width==256
        start=raw.find(t.data1,p);assert start>=p and raw.find(t.data1,start+1)<0
        px=bytearray(t.data1);original=bytes(px);lines=item['ko'].splitlines();font='Galmuri11';masks=[glyph_mask(line,font) for line in lines]
        assert all(m.width<=250 for m in masks),(index,[m.width for m in masks])
        if item.get('kind') in ('chapter','ending'):
            # 원래 장 카드의 영문 타이틀·패널을 보존하고 일본어 부제만 교체.
            y0,y1=(24,40) if item.get('kind')=='ending' else (38,55)
            for yy in range(y0,y1):
                bg=px[yy*256+24]
                for xx in range(24,232):px[yy*256+xx]=bg
            top=26 if item.get('kind')=='ending' else 40;step=13;outline=False
        else:
            px=bytearray(len(px));step=19 if t.height>=128 else 17
            top=(t.height-((len(lines)-1)*step+max(m.height for m in masks)))//2;outline=index!=1090
        for n,mask in enumerate(masks):
            x=(256-mask.width)//2;y=top+n*step;coords=[(x+xx,y+yy) for yy in range(mask.height) for xx in range(mask.width) if mask.getpixel((xx,yy))]
            if outline:
                for xx,yy in coords:
                    for dx in (-1,0,1):
                        for dy in (-1,0,1):
                            if 0<=xx+dx<256 and 0<=yy+dy<t.height:px[(yy+dy)*256+xx+dx]=248
            for xx,yy in coords:px[yy*256+xx]=255
        result[start:start+len(px)]=px
        proof.append((f'{index}:{k}',view_a5(original,256,t.height,pal),view_a5(px,256,t.height,pal)))
        records.append({'resource_index':index,'texture':name,'source':item['ja'],'translation':item['ko'],'font':font,'scaled':False,'dimensions':[256,t.height],'palette_unchanged':True,'pixel_offset':start,'pixel_bytes':len(px)})
    assert len(raw)==len(result)
    return bytes(result),proof,records

def rebuild(s,proof=True):
    specs=json.loads((ROOT/'translation/graphics.json').read_text(encoding='utf8'));fat=bytearray(s.files[86]);items=archive_entries(fat,s.files[87]);pieces=[];records=[];pairs=[];cursor=0
    for j,(rid,data) in enumerate(items):
        if str(j) in specs:
            assert data[:4]==b'DAD\1';raw=dad_decode(data);new,pp,rr=image_text(raw,specs[str(j)],j);pairs+=pp;records+=rr;data=dad_encode(new)
        assert cursor%512==0
        data+=bytes((-len(data))%32);units=cursor//512;size=len(data)//8;assert size<65536 and size%4==0 and units<262144
        struct.pack_into('<IHH',fat,32+j*8,rid,units&65535,size|(units>>16));pieces.append(data);cursor+=len(data)
        pad=(-cursor)%512;pieces.append(bytes(pad));cursor+=pad
    img=b''.join(pieces);newitems=archive_entries(fat,img)
    for j,((rid,a),(nrid,b)) in enumerate(zip(items,newitems)):
        assert rid==nrid
        if str(j) not in specs:assert a==b
    if proof:
        out=ROOT/'work/graphics';out.mkdir(exist_ok=True);height=sum(max(a.height,20)+20 for _,a,_ in pairs);canvas=Image.new('RGB',(560,height),'#5678a0');d=ImageDraw.Draw(canvas);y=0
        for label,a,b in pairs:
            d.text((0,y),label,fill='white');canvas.paste(a,(0,y+16),a);canvas.paste(b,(290,y+16),b);y+=max(a.height,20)+20
        canvas.save(out/'model_text_comparison.png');(out/'model_report.json').write_text(json.dumps({'resources':records,'archive_entries_verified':len(items),'unchanged_entries':len(items)-len(specs),'size':len(img)},ensure_ascii=False,indent=2),encoding='utf8')
    return {86:bytes(fat),87:img},records

if __name__=='__main__':
    from soma import load
    _,s=load();_,records=rebuild(s);print('그림 글자',len(records))
