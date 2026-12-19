# 文字化けする字を「形」で仕分ける。
# 第47〜57回の一部のPDFは、同じ名前のフォントでもページごとに字の割り当てが違う（例：同じコードが「4」にも「扁」にもなる）。
# そこで、怪しい字は印刷された形を画像にして、同じ形どうしをまとめ（クラスタ）、まとまりごとに目で読んだ字を当てる。
#   python3 glyphcls.py build 47 48 ...   … 形を集めてまとめ、/tmp/gc_*.png（確認用）と work/glyphs.json を作る
#   読んだ結果は glyphlabels.json（まとまりの番号 → 字）に書く
import pymupdf as fitz,json,sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
from fontmap_sheet import suspicious,short,RAW
WORK=os.path.join(os.path.dirname(__file__),"work");os.makedirs(WORK,exist_ok=True)
Z=5
TH=float(os.environ.get("GC_TH","0.045"))
def feat(page,bb,size):
    r=fitz.Rect(bb);r=fitz.Rect(r.x0-0.5,r.y0-0.5,r.x1+0.5,r.y1+0.5)
    pix=page.get_pixmap(matrix=fitz.Matrix(Z,Z),clip=r,colorspace=fitz.csGRAY)
    a=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)<140
    ys,xs=np.nonzero(a)
    if len(xs)==0: return None
    a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    h,w=a.shape;s=max(h,w)
    sq=np.zeros((s,s),bool);sq[(s-h)//2:(s-h)//2+h,(s-w)//2:(s-w)//2+w]=a
    im=Image.fromarray((sq*255).astype(np.uint8)).resize((24,24),Image.BILINEAR)
    v=np.asarray(im,np.float32)/255
    # 字の高さ・幅（フォントの大きさに対する割合）と、行の中での上下の位置も手がかりにする
    hz=h/Z/size;wz=w/Z/size;top=((r.y0*Z+ys.min())/Z-bb[1])/size
    return v,np.array([hz,wz,top],np.float32)
def occurrences(rounds):
    for r in rounds:
        for s in ["am","pm"]:
            d=fitz.open(f"{RAW}/{r}_{s}.pdf")
            for p in d:
                for b in p.get_text("rawdict")["blocks"]:
                    for l in b.get("lines",[]):
                        for sp in l["spans"]:
                            for c in sp["chars"]:
                                ch=c["c"]
                                if ch.strip()=="" and ord(ch)>=0x20: continue
                                if suspicious(sp["font"],ch):
                                    yield r,s,p,c["bbox"],sp["size"],short(sp["font"]),ch
def key(r,s,pn,bb): return f"{r}{s}|{pn}|{round(bb[0]*4)}|{round(bb[1]*4)}"
if __name__=="__main__" and sys.argv[1]=="build":
    rounds=[int(x) for x in sys.argv[2:]]
    protos=[];members=[]   # protos: (v,m,sum,count)
    occ={}
    for r,s,p,bb,size,fn,ch in occurrences(rounds):
        f=feat(p,bb,size)
        k=key(r,s,p.number,bb)
        if f is None: occ[k]=-1;continue
        v,m=f;best=-1;bd=9
        for i,(pv,pm) in enumerate(protos):
            if abs(pm[0]-m[0])>0.12 or abs(pm[1]-m[1])>0.12 or abs(pm[2]-m[2])>0.15: continue
            dd=float(np.abs(pv-v).mean())
            if dd<bd: bd,best=dd,i
        if best<0 or bd>TH:
            protos.append((v,m));members.append([]);best=len(protos)-1
        members[best].append((r,s,p.number,bb,fn,ch));occ[k]=best
    json.dump(occ,open(f"{WORK}/glyphs.json","w"))
    np.save(f"{WORK}/glyph_protos.npy",np.array([np.concatenate([v.ravel(),m]) for v,m in protos]))
    # 確認用の画像：まとまりごとに、見本を最大6つ（前後の字つき）
    docs={};font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
    rows=[]
    order=sorted(range(len(members)),key=lambda i:-len(members[i]))
    for i in order:
        mem=members[i];row=Image.new("RGB",(1000,44),"white");dr=ImageDraw.Draw(row)
        dr.text((3,4),f"{i}",fill=(200,0,0),font=font);dr.text((3,22),f"x{len(mem)}",fill=(90,90,90),font=font)
        x=56;step=max(1,len(mem)//6)
        for (r,s,pn,bb,fn,ch) in mem[::step][:6]:
            d=docs.setdefault((r,s),fitz.open(f"{RAW}/{r}_{s}.pdf"))
            rect=fitz.Rect(bb[0]-14,bb[1]-2,bb[2]+14,bb[3]+2)
            pix=d[pn].get_pixmap(matrix=fitz.Matrix(3,3),clip=rect)
            im=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
            ImageDraw.Draw(im).rectangle([(bb[0]-rect.x0)*3-2,0,(bb[2]-rect.x0)*3+2,im.height-1],outline=(255,0,0),width=2)
            im.thumbnail((150,42));row.paste(im,(x,1));x+=im.width+6
        rows.append(row)
    for j in range(0,len(rows),36):
        ts=rows[j:j+36];S=Image.new("RGB",(1000,46*len(ts)),"#999")
        for n,t in enumerate(ts): S.paste(t,(0,n*46))
        S.save(f"/tmp/gc_{j//36:02d}.png")
    print(len(occ),"字",len(protos),"まとまり")
# 補足：数字の「1」とローマ数字の「Ⅰ」は形がよく似ているので、glyphmap.json を作った後に
# 上下のセリフ（横線）の幅の比で分け直している（上が下の0.85倍以上ならⅠ。数字の1は約0.6）。
