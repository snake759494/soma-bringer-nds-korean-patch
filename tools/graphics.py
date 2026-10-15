"""원본 OBP 팔레트와 외곽선을 보존하는 네이티브 비트맵 글자 교체."""
import struct,json
from PIL import Image,ImageDraw
from soma import ROOT,dad_decode,dad_encode

def unpack(b):
    assert b[:4]==b'OBP1'
    w,h=struct.unpack_from('<HH',b,8);ps=struct.unpack_from('<H',b,14)[0]
    assert ps in (32,512)
    pal=list(struct.unpack_from('<'+'H'*(ps//2),b,16))
    raw=b[16+ps:];pixels=[q for z in raw for q in (z&15,z>>4)] if ps==32 else list(raw)
    assert len(pixels)==w*h
    return w,h,pal,pixels

def pack(b,pixels):
    ps=struct.unpack_from('<H',b,14)[0]
    raw=bytes(pixels[2*i]|pixels[2*i+1]<<4 for i in range(len(pixels)//2)) if ps==32 else bytes(pixels)
    return b[:16+ps]+raw

def rgb(c):return tuple(((c>>s)&31)*255//31 for s in (0,5,10))

def render(b):
    w,h,pal,px=unpack(b);im=Image.new('RGB',(w,h));im.putdata([rgb(pal[x]) for x in px]);return im

def glyph_mask(text,font):
    from build import bdf_read
    gs=bdf_read(ROOT/'work/fonts/galmuri'/f'{font}.bdf');height=11 if font=='Galmuri11' else 9
    x=0;boxes=[]
    for c in text:
        (w,h,dx,dy),adv,_=gs[ord(c)]
        if w and h:boxes.append((x+dx,x+dx+w,dy,dy+h))
        x+=adv
    left=min([0]+[b[0] for b in boxes]);right=max([x]+[b[1] for b in boxes]);bottom=min([0]+[b[2] for b in boxes]);top=max([height]+[b[3] for b in boxes])
    im=Image.new('1',(right-left,top-bottom));x=-left
    for c in text:
        (w,h,dx,dy),adv,rows=gs[ord(c)];bw=((w+7)//8)*8
        for yy,row in enumerate(rows):
            for xx in range(w):
                if row>>(bw-1-xx)&1:im.putpixel((x+dx+xx,top-h-dy+yy),1)
        x+=adv
    return im

def paint(px,w,mask,x,y,color,outline=None):
    coords=[(x+xx,y+yy) for yy in range(mask.height) for xx in range(mask.width) if mask.getpixel((xx,yy))]
    if outline is not None:
        for xx,yy in coords:
            for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:px[(yy+dy)*w+xx+dx]=outline
    for xx,yy in coords:px[yy*w+xx]=color

def rebuild(s,proof=True):
    specs={531:('헤드폰',False),532:('헤드폰',True),536:('멀티플레이',False),537:('멀티플레이',True),539:('싱글플레이',False),540:('싱글플레이',True),542:('사운드',False),543:('사운드',True),545:('스테레오',False),546:('스테레오',True)}
    result={};records=[];pairs=[]
    for i,(text,small) in specs.items():
        a=dad_decode(s.files[i]);w,h,pal,px=unpack(a);font='Galmuri9' if small else 'Galmuri11';m=glyph_mask(text,font)
        # 안쪽 단색 면만 지워 선택 상태별 팔레트와 테두리를 보존한다.
        x0,x1,y0,y1=(27,101,12,22) if small else (20,108,9,23)
        for y in range(y0,y1):
            bg=px[y*w+x0]
            for x in range(x0,x1):px[y*w+x]=bg
        fg=min(range(1,len(pal)),key=lambda k:sum((rgb(pal[k])[j]-(250 if small else [87,63,49][j]))**2 for j in range(3)))
        paint(px,w,m,(w-m.width)//2,12 if small else 10,fg)
        b=pack(a,px);result[i]=dad_encode(b);pairs.append((i,render(a),render(b)));records.append({'id':i,'text':text,'font':font,'scaled':False,'dimensions':[w,h],'palette_unchanged':a[:48]==b[:48]})
    # 영상 넘김 안내: 원래 64x16 영역과 버튼 외곽 보존.
    i=80;a=bytes(s.files[i]);w,h,pal,px=unpack(a)
    for y in range(2,13):
        for x in range(35,62):px[y*w+x]=6
    m=glyph_mask('넘김','Galmuri9');paint(px,w,m,39,3,1)
    b=pack(a,px);result[i]=b;pairs.append((i,render(a),render(b)));records.append({'id':i,'text':'START:넘김','font':'Galmuri9','scaled':False})
    # 영문 원 로고와 장식을 그대로 두고 일본어 부제만 한국어로 재제작.
    i=541;a=dad_decode(s.files[i]);w,h,pal,px=unpack(a);colors=[rgb(c) for c in pal]
    for y in range(94,106):
        t=(y-93)/13
        for x in range(86,170):
            c0=colors[px[93*w+x]];c1=colors[px[106*w+x]];c=[c0[j]*(1-t)+c1[j]*t for j in range(3)]
            px[y*w+x]=min(range(len(pal)),key=lambda k:sum((colors[k][j]-c[j])**2 for j in range(3)))
    m=glyph_mask('소마 브링거','Galmuri9');fg=min(range(len(pal)),key=lambda k:sum((colors[k][j]-255)**2 for j in range(3)));ol=min(range(len(pal)),key=lambda k:sum((colors[k][j]-[26,108,160][j])**2 for j in range(3)))
    paint(px,w,m,(w-m.width)//2,96,fg,ol);b=pack(a,px);result[i]=dad_encode(b);pairs.append((i,render(a),render(b)));records.append({'id':i,'text':'소마 브링거','font':'Galmuri9','scaled':False,'palette_unchanged':a[:528]==b[:528]})
    if proof:
        out=ROOT/'work/graphics';out.mkdir(exist_ok=True);canvas=Image.new('RGB',(550,sum(max(a.height,36)+20 for _,a,_ in pairs)),'#404040');d=ImageDraw.Draw(canvas);y=0
        for i,a,b in pairs:
            d.text((0,y),str(i),fill='white');canvas.paste(a,(30,y));canvas.paste(b,(290,y));y+=max(a.height,36)+20
        canvas.save(out/'korean_comparison.png');(out/'report.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    return result,records

if __name__=='__main__':
    from soma import load
    _,s=load();_,records=rebuild(s);print(json.dumps(records,ensure_ascii=False,indent=2))
