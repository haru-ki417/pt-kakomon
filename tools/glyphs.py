# 文字化けしている字（フォントの特殊な割り当て）を集めて、画像で確認できるようにする
import pymupdf as fitz,collections,json,sys
from PIL import Image,ImageDraw,ImageFont
OK="°±×÷²³¹µ·´¨Åαβγδεθλμπστφωχψ–—‐‒―‘’“”…′″"
def bad(ch):
    o=ord(ch);return (o<0x20 and ch not in "\n\t") or (0x80<=o<0x2000 and ch not in OK)
def collect(rounds):
    seen={}
    for r in rounds:
        for s in ["am","pm"]:
            d=fitz.open(f"raw/{r}_{s}.pdf")
            for p in d:
                for b in p.get_text("rawdict")["blocks"]:
                    for l in b.get("lines",[]):
                        for sp in l["spans"]:
                            for c in sp["chars"]:
                                if bad(c["c"]):
                                    k=(r,sp["font"],c["c"])
                                    seen.setdefault(k,[]).append((s,p.number,c["bbox"]))
    return seen
if __name__=="__main__":
    rounds=[int(x) for x in sys.argv[1:]]
    seen=collect(rounds)
    keys=sorted(seen)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
    tiles=[]
    docs={}
    for k in keys:
        r,fn,ch=k;s,pn,bb=seen[k][0]
        d=docs.setdefault((r,s),fitz.open(f"raw/{r}_{s}.pdf"))
        rect=fitz.Rect(bb[0]-40,bb[1]-3,bb[2]+40,bb[3]+3)
        pix=d[pn].get_pixmap(matrix=fitz.Matrix(3,3),clip=rect)
        im=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
        # 字の位置に枠
        dr=ImageDraw.Draw(im);x0=(bb[0]-rect.x0)*3;x1=(bb[2]-rect.x0)*3
        dr.rectangle([x0-1,1,x1+1,im.height-2],outline=(255,0,0),width=2)
        t=Image.new("RGB",(im.width+330,max(im.height,24)),"white");t.paste(im,(330,0))
        ImageDraw.Draw(t).text((4,4),f"{len(tiles)}: r{r} {fn[:16]} {hex(ord(ch))} x{len(seen[k])}",fill=(0,0,0),font=font)
        tiles.append(t)
    json.dump([[k[0],k[1],k[2]] for k in keys],open("/tmp/glyph_keys.json","w"),ensure_ascii=False)
    # 40枚ずつのシートにする
    for i in range(0,len(tiles),40):
        ts=tiles[i:i+40];W=max(t.width for t in ts);H=sum(t.height+4 for t in ts)
        S=Image.new("RGB",(W,H),"#ddd");y=0
        for t in ts: S.paste(t,(0,y));y+=t.height+4
        S.save(f"/tmp/glyph_{i//40}.png")
    print(len(keys),"種類")
