# 字の割り当てが崩れた回で、英数字・記号（0x00〜0xFF）が本当にその字かを、形で確かめる。
# 崩れていない回（第49・50・58〜61回、同じ書体）の字の形を見本にして、いちばん近い見本の字と比べる。
import pymupdf as fitz,json,sys,os,numpy as np,collections
from glyphcls import feat,RAW,key
from fontmap_sheet import short
def chars_of(r,s,pred):
    d=fitz.open(f"{RAW}/{r}_{s}.pdf")
    for p in d:
        if p.number==0: continue
        ox=oy=0
        for b in p.get_text("rawdict")["blocks"]:
            for l in b.get("lines",[]):
                for sp in l["spans"]:
                    if "Ryumin" not in sp["font"]: continue
                    for c in sp["chars"]:
                        if pred(c["c"]): yield p,c["bbox"],sp["size"],c["c"],short(sp["font"])
BR="()（）〈〉"
BRK={"(":"o","（":"o",")":"c","）":"c"}
def bracket(p,bb):
    """かっこの向き（開き・閉じ）と形（丸かっこ・山かっこ）を、印刷された形から決める"""
    pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=fitz.Rect(bb),colorspace=fitz.csGRAY)
    a=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)<140
    ys,xs=np.nonzero(a)
    a=a[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=a.shape
    def lx(fr):
        i=np.nonzero(a[min(h-1,int(fr*(h-1)))])[0];return i.min() if len(i) else 0
    def rx(fr):
        i=np.nonzero(a[min(h-1,int(fr*(h-1)))])[0];return i.max() if len(i) else 0
    if lx(0.5)<lx(0.05): o=True;d0=lx(0.05)-lx(0.5);d1=lx(0.25)-lx(0.5)
    else: o=False;d0=rx(0.5)-rx(0.05);d1=rx(0.5)-rx(0.25)
    ang=d1/max(d0,1)>=0.4
    return ("〈" if o else "〉") if ang else ("（" if o else "）")
asc=lambda ch: ord(ch)<0x100 and ch.strip()!="" or ch in "\n\x85"
if __name__=="__main__":
    # 見本
    ref=collections.defaultdict(list)
    for r in [58,59,60,61,49,50]:
        for s in ["am","pm"]:
            n=0
            for p,bb,size,ch,fn in chars_of(r,s,lambda c: ord(c)<0x100 and c.strip()!="" or c in "（）〈〉＋－＝×÷℃ⅠⅡⅢⅣⅤ"):
                if fn.endswith("."): continue
                if len(ref[ch])>=40: continue
                f=feat(p,bb,size)
                if f is not None: ref[ch].append(np.concatenate([f[0].ravel(),f[1]*3]))
    labels=[];P=[]
    for ch,vs in ref.items():
        for v in vs: labels.append(ch);P.append(v)
    # 形で仕分けて目で読んだまとまり（glyphcls.py / glyphlabels.json）も見本に加える（腿・梢・Ⅱ など）
    GL=json.load(open("glyphlabels.json"));PR=np.load("work/glyph_protos.npy")
    for i,row in enumerate(PR):
        labels.append(GL[str(i)]);P.append(np.concatenate([row[:576],row[576:]*3]))
    P=np.array(P);print("見本",len(set(labels)),"字",len(P))
    GM=json.load(open("glyphmap.json"))
    out=collections.defaultdict(list);fix={}
    for r in [int(x) for x in sys.argv[1:]]:
        for s in ["am","pm"]:
            for p,bb,size,ch,fn in chars_of(r,s,asc):
                k=key(r,s,p.number,bb)
                if k in GM: continue
                f=feat(p,bb,size)
                if f is None: continue
                v=np.concatenate([f[0].ravel(),f[1]*3])
                dd=np.abs(P-v).mean(axis=1);i=int(dd.argmin())
                pred=labels[i]
                d0=float(dd[i])
                if pred in BR and d0<0.07: pred=bracket(p,bb)
                if pred!=ch and not (pred in "()（）" and ch in "()（）" and BRK[pred]==BRK[ch]):
                    out[(ch,pred)].append((r,s,p.number,bb,round(d0,3)))
                    # 置きかえるのは、かっこ・漢字・記号と分かったときだけ（英字どうしの取り違えは見本の差なので置きかえない）
                    if d0<(0.07 if pred in BR else 0.03) and (pred in BR or "\u4e00"<=pred<="\u9fff"): fix[k]=pred
    rows=sorted(out.items(),key=lambda kv:-len(kv[1]))
    for (ch,pred),v in rows: print(repr(ch),"→",repr(pred),len(v),v[0][:3],v[0][4])
    json.dump(fix,open("work/asciimap.json","w"),ensure_ascii=False);print("置きかえ",len(fix))
    json.dump([[ch,pred,[[a,b,c,list(d),e] for a,b,c,d,e in v]] for (ch,pred),v in rows],open("/tmp/asciicheck.json","w"),ensure_ascii=False)
