# 過去問PDF（文字あり）から問題を取り出す
import pymupdf as fitz, re, json, sys, unicodedata
def norm(s):
    return s.replace("\u3000"," ").rstrip()
import figures
QRE=re.compile(r"^[\s\u3000]*(\d{1,3})(?:[\s\u3000]+(?!歳|か月|ヶ月|週間|時間)(.*))?$")
CASE=re.compile(r"次の文により[、，,]?\s*(\d+)\s*[、，,～〜]\s*(\d+)(?:\s*[、，,]\s*(\d+))?\s*の問いに答えよ")
# 外字（字の代わりに小さな画像で印刷された字）。目で確かめて登録したもの：(ファイル, ページ, x) → 字
GAIJI={("49_am",18,406):"θ",("49_am",37,233):"θ",("49_am",37,147):"θ",("49_am",37,149):"θ",("49_am",37,203):"θ",("49_am",43,118):"梢",("49_pm",24,105):"梢",("49_pm",25,118):"梢",("50_pm",25,112):"疼",("50_pm",28,112):"疼"}
import os
from fontmap_sheet import suspicious
GLYPH_ROUNDS={47,48,51,52,54,55,56,57}
_gm=os.path.join(os.path.dirname(os.path.abspath(__file__)),"glyphmap.json")
GMAP=json.load(open(_gm,encoding="utf-8")) if os.path.exists(_gm) else {}
_am=os.path.join(os.path.dirname(os.path.abspath(__file__)),"asciimap.json")   # 英数字のコードで入っていた字（asciicheck.py）
if os.path.exists(_am): GMAP.update(json.load(open(_am,encoding="utf-8")))
def gaiji_hits(page):
    hs=[]
    lines=[(fitz.Rect(l["bbox"]),l["spans"][0]["size"]) for b in page.get_text("dict")["blocks"] for l in b.get("lines",[]) if "".join(s["text"] for s in l["spans"]).strip()]
    ims=[fitz.Rect(i["bbox"]) for i in page.get_image_info() if fitz.Rect(i["bbox"]).height<20 and fitz.Rect(i["bbox"]).width<20]
    ds=[fitz.Rect(x["rect"]) for x in page.get_drawings() if x.get("fill") is not None and (x.get("fill") or (1,1,1))!=(1,1,1)]
    for c in figures.clusters(ims+ds,gap=1.5):
        for (lr,sz) in lines:
            if sz*0.55<=c.height<=sz*1.3 and sz*0.3<=c.width<=sz*1.4 and abs((c.y0+c.y1)/2-(lr.y0+lr.y1)/2)<sz*0.5 and lr.x0-sz*1.5<=c.x0<=lr.x1+sz*1.5:
                hs.append(c);break
    return hs
def lines_of(pdf):
    d=fitz.open(pdf); out=[]; tag=os.path.basename(pdf)[:-4]
    r_,s_=tag.split("_")[0],tag.split("_")[1]
    GR=f"{r_}{s_}" if int(r_) in GLYPH_ROUNDS else None
    for pn,p in enumerate(d):
        # 第47・48回の問題冊子は大きい紙（729×1032）の真ん中にA4の版面がある。A4の範囲に切りそろえて、ほかの回と同じ座標にする
        ox=oy=0
        if abs(p.rect.width-729)<2 and abs(p.rect.height-1032)<2: p.set_cropbox(fitz.Rect(67,95,662,937));ox,oy=67,95
        H=p.rect.height
        gh=gaiji_hits(p);usedg=set()
        figs=[c for c in figures.clusters(figures.graphics_nochoice(p)) if c.width>40 and c.height>30]
        for b in p.get_text("rawdict")["blocks"]:
            if b["type"]!=0: continue
            for l in b["lines"]:
                chars=[]
                for s in l["spans"]:
                    for c in s["chars"]:
                        ch=c["c"]
                        if GR:   # 字の割り当てが崩れている回：形で読んだ字に置きかえる（glyphcls.py）
                            k=f"{GR}|{pn}|{round((c['bbox'][0]+ox)*4)}|{round((c['bbox'][1]+oy)*4)}"
                            if k in GMAP: ch=GMAP[k]
                            elif ch not in " \u3000\u2002\u2003" and suspicious(s["font"],ch): ch="〓"
                        if re.match(r"[\x00-\x08\x0b-\x1f]",ch): continue   # 見えない制御文字は捨てる
                        chars.append(dict(c,c=ch))
                t="".join(c["c"] for c in chars)
                if not t.strip(): continue
                x0,y0,x1,y1=l["bbox"]
                # 外字を差し込む
                for gi,g in enumerate(gh):
                    if gi in usedg: continue
                    if abs((g.y0+g.y1)/2-(y0+y1)/2)<(y1-y0)*0.6 and (abs(x1-g.x0)<4 or abs(x0-g.x1)<4 or x0<g.x0<x1):
                        usedg.add(gi)
                        ch=GAIJI.get((tag,pn,round(g.x0)),"〓")
                        k=sum(1 for c in chars if c["bbox"][0]<g.x0)
                        t=t[:k]+ch+t[k:];x0=min(x0,g.x0);x1=max(x1,g.x1)
                        chars=chars[:k]+[{"c":ch,"bbox":(g.x0,g.y0,g.x1,g.y1)}]+chars[k:]
                        t=re.sub(r"[\s\u2002\u3000]+(?="+re.escape(ch)+")","",t) if not CRE.match(t[:k]+"x") else re.sub(r"(?<=[\.．])[\s\u2002\u3000]+(?="+re.escape(ch)+")","",t)
                # 字と字の間が大きく空いているところ（組合せの「――」が線で描かれている所）に区切りを入れる
                rx=None
                if chars:
                    sz=l["spans"][0]["size"];buf=chars[0]["c"];pend=False;lastc=""
                    for a,bch in zip(chars,chars[1:]):
                        gap=bch["bbox"][0]-a["bbox"][2]
                        if gap>sz*3.2 and a["c"].strip() and bch["c"].strip(): buf+=" ― ";pend=True
                        if not bch["c"].strip() and bch["bbox"][2]-bch["bbox"][0]>sz*3.2: buf+=" ― ";pend=True;continue
                        if pend and bch["c"].strip() and rx is None: rx=bch["bbox"][0]
                        if a["c"].strip(): lastc=a["c"]
                        if lastc in "―─━" and bch["c"].strip() and bch["c"] not in "―─━" and rx is None: rx=bch["bbox"][0]
                        if bch["c"].strip(): pend=False
                        buf+=bch["c"]
                    t=buf
                if y0>H*0.91 or y1<H*0.06: continue          # ヘッダ・フッタ
                if re.fullmatch(r"\s*[A-Z0-9０-９\-－一]+[前後]?[A-Z]?[\-－][0-9]+\s*",t): continue
                cx,cy=(x0+x1)/2,(y0+y1)/2
                infig=any(c.x0-2<=cx<=c.x1+2 and c.y0-2<=cy<=c.y1+2 for c in figs)
                infig=infig and not (QRE.match(t) and x0<100) and not (CRE.match(t) and x0<130)
                fonts=[s["font"] for s in l["spans"]]
                out.append(dict(p=pn,x=x0,y=y0,x1=x1,y1=y1,t=t,infig=infig,rx=rx,bold=any("Bold" in f or "Go" in f[:6] for f in fonts)))
    # ページごとに上から順（同じ高さなら左から）に並べる
    out.sort(key=lambda l:(l["p"],round(l["y"]/3),l["x"]))
    return d,out
CRE=re.compile(r"^[\s\u3000]*([1-5１-５])(?:[．．、]|\.(?![0-9]))[\s\u3000]*(.*)$")   # 「5.1 kgf」の小数は選択肢番号ではない
def join(a,b):
    if not a: return b
    if re.search(r"[A-Za-z0-9]$",a) and re.match(r"^[A-Za-z]",b): return a+" "+b
    return a+b
def merge_rows(L):
    # 組合せ問題：「1．見学 ―― 歩行練習」のように同じ行の右側にある文字を選択肢につなげる
    used=set()
    for i,l in enumerate(L):
        if not CRE.match(l["t"]): continue
        right=[j for j,m in enumerate(L) if j!=i and j not in used and m["p"]==l["p"] and abs(m["y"]-l["y"])<3.5 and m["x"]>l["x1"]-1 and not CRE.match(m["t"]) and not (QRE.match(m["t"]) and m["x"]<100)]
        for j in sorted(right,key=lambda j:L[j]["x"]):
            if not l.get("rx"): l["rx"]=L[j]["x"]
            sep=" ― " if (L[j]["x"]-l["x1"]>20 or re.search(r"[\s\u2002\u2003\u3000]$",l["t"]) or re.match(r"^[\s\u2002\u2003\u3000]",L[j]["t"])) else ""
            l["t"]=l["t"].rstrip()+sep+L[j]["t"].strip();l["x1"]=L[j]["x1"];used.add(j)
    return [l for j,l in enumerate(L) if j not in used]
def tidy(s):
    # 区切り：en/em スペースを含む空白の並び →「 ― 」
    s=re.sub(r"[\u2002\u2003\u3000 ]*[\u2002\u2003][\u2002\u2003\u3000 ]*"," ― ",s)
    # 字の間をあけるための全角スペース（「見　学」「自　　　殺」）は詰める
    s=re.sub(r"(?<=[^\s―])\u3000+(?=[^\s―])","",s)
    s=s.replace("\u3000"," ")
    s=re.sub(r"[\s]*[―─━‐－]{2,}[\s]*"," ― ",s)
    s=re.sub(r"(?<=[^\sA-Za-z0-9]) {3,}(?=[^\s])"," ― ",s)
    s=re.sub(r"(?:\s*―\s*){2,}"," ― ",s)
    s=re.sub(r"\s*―\s*"," ― ",s)
    s=re.sub(r" ― (?=[がをはにのでともへやか][^\u3040-\u309f]?)","",s)   # 助詞の前で区切られることはない
    s=re.sub(r"^\s*―\s*|\s*―\s*$","",s)
    return s.strip()
def parse(pdf):
    d,L=lines_of(pdf);L=merge_rows(L)
    # 問題の始まり：番号が1から順に増える行
    starts=[];exp=1
    for i,l in enumerate(L):
        m=QRE.match(l["t"])
        if exp==100 and l["x"]<100 and re.match(r"^[\s\u3000]*0?0[\s\u3000]",l["t"]) and (not m or int(m.group(1))==0):
            l["t"]=re.sub(r"^[\s\u3000]*0?0","100",l["t"]);m=QRE.match(l["t"])
        if m and int(m.group(1))==exp and l["x"]<100 and (m.group(2) or "").strip()!="" or (m and int(m.group(1))==exp and l["x"]<100 and not m.group(2)):
            starts.append(i);exp+=1
    qs=[]
    for k,si in enumerate(starts):
        ei=starts[k+1] if k+1<len(starts) else len(L)
        seg=L[si:ei]
        n=k+1
        first=QRE.match(seg[0]["t"]).group(2) or ""
        stem="";choices=[];cur=None;ctx=None;lasty=None
        body=([dict(seg[0],t=first)] if first.strip() else [])+seg[1:]
        for l in body:
            t=l["t"]
            if l.get("infig"): continue
            if CASE.search(t):
                cm=CASE.search(t);ctx={"for":[int(x) for x in cm.groups() if x],"text":"","p":l["p"],"y":l["y"]};cur="x";continue
            if cur=="x":
                if t.startswith("\u3000") or t.startswith(" \u3000"): ctx["text"]+="\n"+t.strip()
                else: ctx["text"]=join(ctx["text"],t.strip())
                continue
            if re.fullmatch(r"[\s\u3000]*(別[\s\u3000]*冊|No\.\s*\d+)[\s\u3000]*",t): continue
            m=CRE.match(t)
            if m and len(choices)<5 and int(unicodedata.normalize("NFKC",m.group(1)))==len(choices)+1:
                choices.append(m.group(2).strip());cur="c";cx=l["x"];rx=l.get("rx");continue
            if cur=="c" and choices and (cx+3<l["x"]<cx+60 or (rx and abs(l["x"]-rx)<16)) and not CRE.match(t):
                choices[-1]=join(choices[-1],t.strip());continue
            if t.startswith("\u3000") or t.startswith(" \u3000"):
                stem+="\n"+t.strip()
            else:
                stem=join(stem,t.strip())
            cur="s"
        if len(choices)!=5:
            # 選択肢が図の中や2列に並んでいる：範囲内の「N．」をすべて拾う
            found={}
            for l in body:
                for m in re.finditer(r"(?:^|[\s\u3000])([1-5])[\.．][\s\u3000]*([^\s\u3000][^\u3000]*?)(?=[\s\u3000]+[1-5][\.．]|$)",l["t"]):
                    k=int(m.group(1))
                    if k not in found: found[k]=m.group(2).strip()
            if len(found)==5:
                choices=[found[k] for k in range(1,6)]
                for v in choices: stem=stem.replace(v,"")
                stem=re.sub(r"[1-5][\.．]","",stem) if False else stem
        # 問いの文（〜どれか。〜選べ。）のあとに句点のない語が続くのは図のラベルなので消す
        m=list(re.finditer(r"(どれか。|選べ。|答えよ。)",stem))
        if m:
            tail=stem[m[-1].end():]
            if tail and "。" not in tail and "）" not in tail[-2:]: stem=stem[:m[-1].end()]
        # 文の終わりのあとに残った短い数字や記号（ページ番号・図のラベル）は消す
        stem=re.sub(r"(?<=。)[\s\u3000]*[0-9A-Za-z\x00-\x1f ]{1,4}$","",stem)
        choices=[tidy(c) for c in choices]
        qs.append(dict(n=n,page=seg[0]["p"],y0=seg[0]["y"],stem=stem.strip(),choices=choices,
                       pages=sorted(set(l["p"] for l in seg)),last=(seg[-1]["p"],seg[-1]["y1"]),ctx=ctx))
    # 症例文は、指定された問題に付ける
    for q in qs:
        if q["ctx"]:
            c=q["ctx"];q["ctx"]=None
            for x in qs:
                if x["n"] in c["for"]: x["case"]=c["text"].strip();x["caseset"]=c["for"];x["casepos"]=(c["p"],c["y"])
            q["cut"]=(c["p"],c["y"])      # この問題の範囲は症例の見出しの手前まで
    return d,L,qs
if __name__=="__main__":
    d,L,qs=parse(sys.argv[1])
    print(len(qs),"questions; choices!=5:",[q["n"] for q in qs if len(q["choices"])!=5])
    for q in qs[:3]+qs[9:12]: print(json.dumps(q,ensure_ascii=False)[:400])
