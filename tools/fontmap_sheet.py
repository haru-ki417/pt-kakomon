# 特殊な割り当てのフォント（名前が「.」で終わる字形のサブセット、PIStd など）と、ふつうのフォントの見えない字を集めて、
# 目で読むための一覧画像を作る。読んだ結果は fontmap.json に「回|フォント|字のコード」→ 字 で書く
import pymupdf as fitz,json,sys,os
from PIL import Image,ImageDraw,ImageFont
RAW=os.environ.get("MHLW_RAW",os.path.join(os.path.dirname(__file__),"raw"))
OK="°±×÷²³µαβγδεθλμπσστφωχψ–—―‘’“”…′″①②③④⑤"
def short(f): return f.split("+")[-1]
def suspicious(font,ch):
    f=short(font);o=ord(ch)
    if f.endswith(".") or "PIStd" in f: return True
    return (o<0x20 and ch not in "\n\t ") or (0x7f<=o<0x3000 and ch not in OK)
def collect(rounds):
    seen={}
    for r in rounds:
        for s in ["am","pm"]:
            d=fitz.open(f"{RAW}/{r}_{s}.pdf")
            for p in d:
                if p.number==0: continue
                for b in p.get_text("rawdict")["blocks"]:
                    for l in b.get("lines",[]):
                        for sp in l["spans"]:
                            for c in sp["chars"]:
                                if c["c"].strip()=="" and ord(c["c"])>=0x20: continue
                                if suspicious(sp["font"],c["c"]):
                                    seen.setdefault((r,short(sp["font"]),c["c"]),[]).append((s,p.number,c["bbox"]))
    return seen
if __name__=="__main__":
    rounds=[int(x) for x in sys.argv[1:]]
    seen=collect(rounds);keys=sorted(seen)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
    docs={};tiles=[]
    for i,k in enumerate(keys):
        r,fn,ch=k
        row=Image.new("RGB",(900,50),"white");dr=ImageDraw.Draw(row)
        dr.text((4,16),f"{i}",fill=(200,0,0),font=font)
        x=50
        for (s,pn,bb) in seen[k][:2]:
            d=docs.setdefault((r,s),fitz.open(f"{RAW}/{r}_{s}.pdf"))
            rect=fitz.Rect(bb[0]-38,bb[1]-2,bb[2]+38,bb[3]+2)
            pix=d[pn].get_pixmap(matrix=fitz.Matrix(3,3),clip=rect)
            im=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
            ImageDraw.Draw(im).rectangle([(bb[0]-rect.x0)*3-2,0,(bb[2]-rect.x0)*3+2,im.height-1],outline=(255,0,0),width=2)
            im.thumbnail((400,48));row.paste(im,(x,1));x+=im.width+20
        tiles.append(row)
    json.dump([[k[0],k[1],ord(k[2])] for k in keys],open("/tmp/fm_keys.json","w"))
    for j in range(0,len(tiles),30):
        ts=tiles[j:j+30];S=Image.new("RGB",(900,52*len(ts)),"#bbb")
        for n,t in enumerate(ts): S.paste(t,(0,n*52))
        S.save(f"/tmp/fm_{j//30:02d}.png")
    print(len(keys))
