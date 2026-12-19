# 問題ごとに図の範囲を切り出す
import pymupdf as fitz, re
from PIL import Image
import io, os
FOOT=0.91; HEAD=0.06
GFOOT=0.895   # 図形はページ番号の飾り線（下の方）を含めない
def graphics(page):
    H=page.rect.height; out=[]
    W=page.rect.width
    for d in page.get_drawings():
        r=d["rect"]
        if r.y0>H*GFOOT: continue
        f=d.get("fill");c=d.get("color")
        if c is None and (f is None or min(f)>0.97): continue          # 白い塗り・見えない枠
        if r.x0<12 or r.x1>W-12: continue                                # トンボ（裁ち落としの目印）
        if r.y0>H*FOOT or r.y1<H*HEAD: continue
        if r.width<1.5 and r.height<1.5: continue
        if r.width>page.rect.width*0.9 and r.height>page.rect.height*0.8: continue   # 枠
        r=fitz.Rect(r)
        if r.height<1: r.y0-=0.6;r.y1+=0.6
        if r.width<1: r.x0-=0.6;r.x1+=0.6
        out.append(r)
    for im in page.get_image_info():
        r=fitz.Rect(im["bbox"])
        if r.y0>H*GFOOT or r.y1<H*HEAD: continue
        out.append(r)
    return out
CHOICE=re.compile(r"^[\s\u3000]*[1-5１-５][\.．]")
def graphics_nochoice(page):
    """選択肢の行にある横線（組合せの「――」）を除いた図形"""
    rows=[fitz.Rect(l["bbox"]) for b in page.get_text("dict")["blocks"] if b["type"]==0 for l in b["lines"] if CHOICE.match("".join(s["text"] for s in l["spans"]))]
    out=[]
    for r in graphics(page):
        if r.height<3 and any(r.y0>=row.y0-2 and r.y1<=row.y1+2 for row in rows): continue
        out.append(r)
    return out
def clusters(rs,gap=14):
    """近い図形どうしをまとめる"""
    cs=[]
    for r in rs:
        r=fitz.Rect(r);merged=True
        while merged:
            merged=False
            for c in cs:
                if fitz.Rect(c.x0-gap,c.y0-gap,c.x1+gap,c.y1+gap).intersects(r):
                    r|=c;cs.remove(c);merged=True;break
        cs.append(r)
    return cs
def union(rs):
    u=fitz.Rect(rs[0])
    for r in rs[1:]: u|=r
    return u
def page_rot(page):
    """別冊のページが横向きに印刷されているとき（「No.」の文字が縦に並ぶ）、正しい向きに戻す回転角"""
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines",[]):
            if "No" in "".join(s["text"] for s in l["spans"]):
                if tuple(l["dir"])==(0.0,-1.0): return -90
                if tuple(l["dir"])==(0.0,1.0): return 90
    return 0
def render(page,rect,path,zoom=2.4,rotate=0):
    pix=page.get_pixmap(matrix=fitz.Matrix(zoom,zoom),clip=rect,alpha=False)
    im=Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    if rotate: im=im.rotate(rotate,expand=True,fillcolor=(255,255,255))
    # 余白を詰める
    g=im.convert("L").point(lambda v:0 if v>245 else 255); bb=g.getbbox()
    if bb: im=im.crop((max(0,bb[0]-8),max(0,bb[1]-8),min(im.width,bb[2]+8),min(im.height,bb[3]+8)))
    os.makedirs(os.path.dirname(path),exist_ok=True)
    im.save(path,"WEBP",quality=78,method=6)
    return im.size
def question_regions(doc,qs):
    """各問題の（ページ, y範囲）の一覧"""
    regs={}
    for i,q in enumerate(qs):
        nxt=qs[i+1] if i+1<len(qs) else None
        rs=[]
        for p in range(q["page"], (nxt["page"] if nxt else q["page"])+1):
            page=doc[p];H=page.rect.height
            y0=q["y0"]-4 if p==q["page"] else H*HEAD
            y1=(nxt["y0"]-4) if (nxt and p==nxt["page"]) else H*FOOT
            if q.get("cut") and p==q["cut"][0]: y1=min(y1,q["cut"][1]-4)
            if q.get("cut") and p>q["cut"][0]: continue
            if y1-y0>20: rs.append((p,y0,y1))
        regs[q["n"]]=rs
        # 症例文の範囲（最初の症例問題の手前まで）
        if q.get("casepos") and q["n"]==q["caseset"][0]:
            cp,cy=q["casepos"];rr=[]
            for p in range(cp,q["page"]+1):
                page=doc[p];H=page.rect.height
                y0=cy-4 if p==cp else H*HEAD
                y1=q["y0"]-4 if p==q["page"] else H*FOOT
                if y1-y0>20: rr.append((p,y0,y1))
            regs["case%d"%q["n"]]=rr
    return regs
def crop_question(doc,regs,n,path):
    """問題の範囲にある図をまとめて切り出す。図がなければ None"""
    shots=[]
    for (p,y0,y1) in regs[n]:
        page=doc[p]
        gs=[r for r in graphics_nochoice(page) if r.y0>=y0-2 and r.y1<=y1+2]
        # 「別冊 No.」の囲みと、文字の代わりに描かれた小さな字（θなど）は図ではない
        labels=[fitz.Rect(l["bbox"]) for b in page.get_text("dict")["blocks"] if b["type"]==0 for l in b["lines"] if re.search(r"別|冊|^\s*No\.?[\s\u3000]*\d+",("".join(s["text"] for s in l["spans"])))]
        keep=[]
        for c in clusters(gs,gap=3):
            if c.width<16 and c.height<16: continue
            if any(c.contains(lb) for lb in labels): continue
            keep+= [r for r in gs if c.contains(r)]
        gs=keep
        if not gs: continue
        u=union(gs)
        if u.width<25 or u.height<25: continue
        # 図の中の文字（ラベル）も入るように、範囲内の文字で図に重なる行を足す
        for b in page.get_text("dict")["blocks"]:
            if b["type"]!=0: continue
            for l in b["lines"]:
                r=fitz.Rect(l["bbox"])
                if r.y0>=y0 and r.y1<=y1 and r.intersects(fitz.Rect(u.x0-4,u.y0-4,u.x1+4,u.y1+4)) and not re.match(r"^[\s\u3000]*[1-5][\.．]",("".join(s["text"] for s in l["spans"]))):
                    u|=r
        u=fitz.Rect(u.x0-6,u.y0-6,u.x1+6,u.y1+6)&page.rect
        shots.append((page,u))
    if not shots: return None
    if len(shots)==1:
        return [render(shots[0][0],shots[0][1],path)]
    out=[]
    for k,(pg,u) in enumerate(shots):
        out.append(render(pg,u,path.replace(".webp",f"_{k+1}.webp")))
    return out
def ocr_labels(page):
    """いくつかの倍率で試して、見つかった番号をまとめる（読み取りは倍率でぶれることがある）"""
    labs=[]
    for z in (3,4,2.5):
        for no,y in _ocr_labels(page,z):
            if not any(n==no and abs(y-v)<10 for n,v in labs): labs.append((no,y))
    return labs
def _ocr_labels(page,Z):
    """「No. 3」が字ではなく線や画像で印刷されている別冊のために、ページを横長の帯に分けて画像にし、読み取る（tesseract）"""
    import subprocess,tempfile,os
    H=page.rect.height;W=page.rect.width
    labs=[]
    with tempfile.TemporaryDirectory() as td:
        y0=0
        while y0<H*FOOT:
            clip=fitz.Rect(0,y0,W,min(H,y0+H*0.14))
            fn=os.path.join(td,"p.png");page.get_pixmap(matrix=fitz.Matrix(Z,Z),clip=clip,colorspace=fitz.csGRAY).save(fn)
            out=subprocess.run(["tesseract",fn,"-","--psm","11","-l","eng","tsv"],capture_output=True,text=True,env=dict(os.environ,OMP_THREAD_LIMIT="1")).stdout
            words=[l.split("\t") for l in out.splitlines()[1:]]
            words=[w for w in words if len(w)==12 and w[11].strip()]
            for w in words:
                t=w[11].strip();x,y,wd=int(w[6]),int(w[7]),int(w[8])
                m=re.fullmatch(r"N[oO0][\.,]?(\d{1,2})",t)
                no=int(m.group(1)) if m else None
                if no is None and re.fullmatch(r"N[oO0][\.,]?",t):
                    cand=[v for v in words if re.fullmatch(r"\d{1,2}",v[11].strip()) and abs(int(v[7])-y)<20 and 0<int(v[6])-(x+wd)<70*Z]
                    cand.sort(key=lambda v:int(v[6]))
                    if cand: no=int(cand[0][11].strip())
                yy=y0+y/Z
                if no is not None and yy<H*FOOT and not any(n==no and abs(yy-v)<10 for n,v in labs): labs.append((no,yy))
            y0+=H*0.1
    return labs
def bessatsu(doc):
    """別冊の No. ごとの範囲 {No: [(page,rect)]}"""
    res={}
    for page in doc:
        H=page.rect.height
        labs=[]
        LS=[(("".join(s["text"] for s in l["spans"])).translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉","0123456789")),l["bbox"]) for b in page.get_text("dict")["blocks"] if b["type"]==0 for l in b["lines"]]
        for t,bb in LS:
            m=re.search(r"No\.?[\s\u3000]*(\d+)",t)
            if not m and re.fullmatch(r"\s*No\.?\s*",t):   # 「No.」と番号が別の行になっている別冊
                near=[(x,b2) for x,b2 in LS if re.fullmatch(r"\s*\d{1,2}\s*",x) and ((abs(b2[1]-bb[1])<6 and 0<=b2[0]-bb[2]<40) or (abs(b2[0]-bb[0])<6 and 0<=bb[1]-b2[3]<40))]   # 横書き・縦向き
                if near: m=re.match(r"\s*(\d+)",min(near,key=lambda v:v[1][0])[0])
            if m and bb[1]<H*FOOT: labs.append((int(m.group(1)),bb[1]))
        if not labs: labs=ocr_labels(page)
        labs.sort(key=lambda x:x[1])
        gs=graphics(page)
        for i,(no,y) in enumerate(labs):
            y1=labs[i+1][1]-4 if i+1<len(labs) else H*FOOT
            inside=gs if len(labs)==1 else [r for r in gs if r.y0>=y-4 and r.y1<=y1+2]
            if not inside: continue
            u=union(inside)
            res.setdefault(no,[]).append((page.number,fitz.Rect(u.x0-6,u.y0-6,u.x1+6,u.y1+6)&page.rect))
    return res
