# 文字のないスキャン画像の回（第41〜46回・第53回）：問題ごとに問題冊子の画像を切り出す
# 問題番号の位置だけを tesseract で読み取り、問題文そのものは画像のまま使う（読み取りの誤りを入れないため）
import pymupdf as fitz,subprocess,tempfile,os,re,json,sys
from PIL import Image
RAW=os.environ.get("MHLW_RAW",os.path.join(os.path.dirname(os.path.abspath(__file__)),"raw"))
def page_img(page,dpi=200):
    z=dpi/72;pix=page.get_pixmap(matrix=fitz.Matrix(z,z),colorspace=fitz.csGRAY)
    return Image.frombytes("L",[pix.width,pix.height],pix.samples),z
def ocr_words(im,lang="jpn+eng",psm="4"):
    with tempfile.TemporaryDirectory() as td:
        fn=os.path.join(td,"p.png");im.save(fn)
        out=subprocess.run(["tesseract",fn,"-","-l",lang,"--psm",psm,"tsv"],capture_output=True,text=True,env=dict(os.environ,OMP_THREAD_LIMIT="1")).stdout
    ws=[]
    for l in out.splitlines()[1:]:
        f=l.split("\t")
        if len(f)==12 and f[11].strip(): ws.append(dict(x=int(f[6]),y=int(f[7]),w=int(f[8]),h=int(f[9]),t=f[11].strip(),line=(f[2],f[3],f[4]),conf=float(f[10])))
    return ws
NUM=re.compile(r"^(?:問題|問|間題)?(\d{1,3})[\.．]?$")
def starts(doc,first_page=2):
    """各ページの左端にある問題番号（と「次の文により」の症例文）の位置を、1から順に探す"""
    exp=1;found=[];cases=[];info={}
    for pn in range(first_page,len(doc)):
        im,z=page_img(doc[pn]);W,H=im.size;info[pn]=(W,H,z)
        ws=ocr_words(im.crop((0,0,int(W*0.3),int(H*0.95))),psm="11")
        # 「問題」と番号が別の語になっていることがある
        toks=[]
        for i,w in enumerate(ws):
            t=w["t"]
            if t in ("問題","問","間題") and i+1<len(ws) and re.fullmatch(r"\d{1,3}",ws[i+1]["t"]) and abs(ws[i+1]["y"]-w["y"])<15:
                toks.append((w["y"],int(ws[i+1]["t"]),w["x"]));continue
            m=NUM.match(t)
            if m: toks.append((w["y"],int(m.group(1)),w["x"]))
            if t.startswith("次の文") or t.startswith("次の"):
                cases.append((pn,w["y"],w["x"]))
        toks.sort()
        for y,n,x in toks:
            if n==exp and x<W*0.2:
                found.append(dict(n=n,p=pn,y=y,x=x));exp+=1
        if exp>100: break
    return found,cases,info
import numpy as np
def text_lines(im):
    """インクの横方向の投影で行に分け、各行の（上, 下, 左端）を返す"""
    a=(np.asarray(im)<160).copy();H,W=a.shape
    a[:,a.sum(axis=0)>H*0.3]=False          # スキャンの縁や長い縦線は消す
    a[a.sum(axis=1)>W*0.6,:]=False          # 長い横線も
    rows=a[:, int(W*0.04):int(W*0.96)].sum(axis=1)
    lines=[];y=int(H*0.04)
    while y<int(H*0.905):
        if rows[y]>0:
            y0=y
            while y<H and (rows[y]>0 or (y+1<H and rows[y+1]>0) or (y+2<H and rows[y+2]>0)): y+=1
            if 12<=y-y0<=70:
                cols=a[y0:y,:].sum(axis=0);xs=np.nonzero(cols>=2)[0]
                if len(xs): lines.append((y0,y,int(xs.min()),int(xs.max())))
        y+=1
    return lines
def line_starts(im):
    W=im.size[0];L=text_lines(im)
    if not L: return []
    x0=min(l[2] for l in L)
    return [l for l in L if l[2]<=x0+W*0.008],x0
FUZ=str.maketrans({"l":"1","I":"1","|":"1","i":"1","O":"0","o":"0","S":"5","s":"5","B":"8","Z":"2","z":"2","q":"9","g":"9","b":"6","G":"6","T":"7","A":"4","１":"1","２":"2","３":"3","４":"4","５":"5","６":"6","７":"7","８":"8","９":"9","０":"0"})
def lead_num(t,exp):
    """行の頭の番号を読む。問題番号のすぐ後ろの数字（「8 55歳」→「855」）とつながっても、期待する番号で始まれば認める"""
    t=re.sub(r"^[‘’'\"|\[\]()（）「」『』.,:;・\-—_~`!*、。°]+","",t)   # 行の頭のごみ（記号だけ）を除く
    t=re.sub(r"^[問間閲聞]?[題顕題頭]?\s*","",t)   # 「問題12」（第41〜44回の書き方。読み取りで字がくずれることがある）
    m=re.match(r"^([0-9lI|iOoSsBZzqgbGTA１-９０]{1,5})",t)
    if not m: return None
    s=m.group(1).translate(FUZ)
    if not s.isdigit(): return None
    if re.match(r"[\.．,，、]",t[m.end():m.end()+1]) and len(s)<=1: return None   # 「3.」「4,」は選択肢の番号
    return exp if s.startswith(str(exp)) else int(s)
def find_starts(doc,first_page):
    exp=1;found=[];info={}
    for pn in range(first_page,len(doc)):
        im,z=page_img(doc[pn]);W,H=im.size;info[pn]=(W,H,z)
        L=text_lines(im)
        wide=[l for l in L if l[3]-l[2]>W*0.35]   # 本文の行（横に長い行）だけで左端を決める（図の線に引っぱられないように）
        if not wide: continue
        x0=min(l[2] for l in wide)
        for (y0,y1,xl,xr) in L:
            if xl>x0+W*0.03 or xl<x0-W*0.012: continue
            ws=ocr_words(im.crop((max(0,xl-10),max(0,y0-6),min(W,xl+520),min(H,y1+6))),psm="7")
            t="".join(w["t"] for w in ws).replace(" ","")
            if t.startswith("次の文") or t.startswith("次の") and "問" in t[:14]:
                found.append(dict(case=True,p=pn,y=y0,t=t[:20]));continue
            n=lead_num(t,exp)
            if n==exp:
                found.append(dict(n=n,p=pn,y=y0,t=t[:20]));exp+=1
        if exp>100: break
    return found,info
def ocr_lines(im,psm="4"):
    ws=ocr_words(im,psm=psm);lines={}
    for w in ws: lines.setdefault(w["line"],[]).append(w)
    out=[]
    for k,v in lines.items():
        v.sort(key=lambda w:w["x"])
        out.append(dict(x=v[0]["x"],y=min(w["y"] for w in v),y1=max(w["y"]+w["h"] for w in v),x1=max(w["x"]+w["w"] for w in v),t="".join(w["t"] for w in v),first=v[0]["t"]))
    out.sort(key=lambda l:l["y"])
    return out
def find_starts2(doc,first_page,last=100):
    exp=1;found=[];info={};xsp={0:[],1:[]};cands=[]
    for pn in range(first_page,len(doc)):
        im,z=page_img(doc[pn]);W,H=im.size;info[pn]=(W,H,z)
        a=(np.asarray(im)<160).copy();a[:,a.sum(axis=0)>H*0.3]=False
        im2=Image.fromarray(np.where(a,0,255).astype(np.uint8))
        L=[l for l in ocr_lines(im2) if l["y"]<H*0.93]
        wide=[l for l in L if l["x1"]-l["x"]>W*0.3]
        if not L: continue
        # 問題番号の列：それまでに見つかった問題番号の位置（なければこのページの本文の左端）
        xs=xsp[pn%2]   # 見開きの左右のページで余白が違うので、偶数・奇数ページごとに覚える
        xref=sorted(xs)[len(xs)//2] if len(xs)>=3 else (min(l["x"] for l in wide) if wide else min(l["x"] for l in L))
        # 図の多いページでは tesseract が行を見落とすことがあるので、インクの投影で見つけた行も1行ずつ読み足す
        for (y0,y1,xl,xr) in text_lines(im):
            if abs(xl-xref)<=W*0.015 and not any(abs(l["y"]-y0)<18 and abs(l["x"]-xl)<W*0.03 for l in L):
                ws=ocr_words(im.crop((max(0,xl-10),max(0,y0-6),min(W,xl+520),min(H,y1+6))),psm="7")
                t="".join(w["t"] for w in ws).replace(" ","")
                if t: L.append(dict(x=xl,y=y0,y1=y1,x1=xr,t=t,first=t))
        L.sort(key=lambda l:l["y"])
        prev_bottom=-999
        for l in L:
            gap=l["y"]-prev_bottom;prev_bottom=max(prev_bottom,l["y1"])
            t=l["t"]
            # 症例文の見出しのすぐ後の段落（「75歳の男性…」）は問題番号と間違えやすい。空白の行をはさんだ行だけを問題の始まりとみなす
            in_case=found and found[-1].get("case") and found[-1]["p"]==pn and gap<55
            if in_case and not (t.startswith("次の")): continue
            # 症例文の見出し（第41〜44回は字下げしてある）
            if (t.startswith("次の文") or (t.startswith("次の") and "答え" in t[:24])) and abs(l["x"]-xref)<W*0.1:
                found.append(dict(case=True,p=pn,y=l["y"],t=t[:24]));continue
            if abs(l["x"]-xref)>W*0.03: continue
            n=lead_num(t,exp)
            # 「問題N」で始まる行は、番号の数字が読み違えられていても次の問題とみなす（第41〜44回）
            if n!=exp and re.match(r"^[問間閲聞][題顕頭]",t) and abs(l["x"]-xref)<W*0.015: n=exp
            if n!=exp and lead_num(t,exp+1)==exp+1 and abs(l["x"]-xref)<W*0.015:
                # 1つ飛んだ：その間にある、番号の列から始まる行を、読めなかった問題番号とみなす
                prev=found[-1] if found else dict(p=first_page,y=0)
                miss=[c for c in cands if (c["p"],c["y"])>(prev["p"],prev["y"]) and abs(c["x"]-xref)<W*0.012 and c["w"]>W*0.2]
                if miss:
                    c=miss[0];found.append(dict(n=exp,p=c["p"],y=c["y"],t=c["t"][:20],guess=True));exp+=1
                    n=exp
            prevq=[f for f in found if not f.get("case")]
            same_line=prevq and prevq[-1]["p"]==pn and l["y"]-prevq[-1]["y"]<40   # 同じ行を2回読んだもの
            if n==exp and exp<=last and not same_line:
                found.append(dict(n=n,p=pn,y=l["y"],t=t[:20]));exp+=1;xs.append(l["x"])
            else:
                cands.append(dict(p=pn,y=l["y"],x=l["x"],w=l["x1"]-l["x"],t=t))
        if exp>last: break
    return found,info
def first_question_page(doc):
    """注意事項（表紙の次のページ）より後で、最初のページ"""
    last=0
    for pn in range(0,min(5,len(doc))):
        im,z=page_img(doc[pn],dpi=150)
        t="".join(w["t"] for w in ocr_words(im,psm="4"))
        if any(k in t for k in ["注意事","指示があるまで","解答方法","試験問題の数","答案用紙","解答時間"]): last=pn
    return last+1
def ink_bounds(a):
    ys,xs=np.nonzero(a)
    return (xs.min(),ys.min(),xs.max(),ys.max()) if len(xs) else None
def content_bottom(im):
    """本文の下端。ページ下の25%にある、左側にインクのない行（ノンブル「— 1 —」や右下のコード）は本文ではない。
    スキャンのごみ（小さな点）は数えない"""
    a=(np.asarray(im)<160).copy();H,W=a.shape
    a[:,a.sum(axis=0)>H*0.3]=False
    rows=a[:,int(W*0.04):int(W*0.96)].sum(axis=1)
    on=rows>=5
    y=H-1;bottom=H-1
    while y>H*0.72:
        if on[y]:
            y1=y
            while y>0 and (on[y] or on[y-1] or on[max(0,y-2)] or on[max(0,y-3)]): y-=1
            band=a[y:y1+1]
            if band[:,int(W*0.04):int(W*0.35)].sum()<25: bottom=y-8;continue   # 足もとの行：もっと上を見る
            return min(H-1,y1+12)
        y-=1
    return bottom
def crop_region(im,y0,y1,path):
    W,H=im.size
    a=np.asarray(im)<170
    a=a.copy();a[:,a.sum(axis=0)>H*0.3]=False
    sub=a[y0:y1,int(W*0.03):int(W*0.97)]
    b=ink_bounds(sub)
    if not b or (b[3]-b[1])<10: return None
    x0=int(W*0.03)+b[0];x1=int(W*0.03)+b[2]
    box=(max(0,x0-14),max(0,y0+b[1]-12),min(W,x1+14),min(H,y0+b[3]+12))
    c=im.crop(box)
    # 縁の縦線を白く
    ca=np.asarray(c).copy();cb=ca<170
    ca[:,cb.sum(axis=0)>c.size[1]*0.85]=255
    c=Image.fromarray(ca)
    if c.size[0]>1100: c=c.resize((1100,int(c.size[1]*1100/c.size[0])),Image.LANCZOS)
    os.makedirs(os.path.dirname(path),exist_ok=True)
    c.save(path,"WEBP",quality=62,method=6)
    return c.size
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import figures,answers
def build_round(r,old=False):
    import time
    import answers_manual
    ans=answers_manual.parse(r) if r in answers_manual.MANUAL else answers.parse_ans(f"{RAW}/{r}_ans.pdf")
    rnd={"r":r,"qs":[],"scan":True};issues=[]
    for ses in ["am","pm"]:
        doc=fitz.open(f"{RAW}/{r}_{ses}.pdf")
        fp=first_question_page(doc)
        st,info=find_starts_mondai(doc,fp) if r<=44 else ([],{})
        if sum(1 for x in st if not x.get("case"))<90: st,info=find_starts2(doc,fp)   # 「問題N」の形でない回
        qs=[x for x in st if not x.get("case")]
        if len(qs)!=100: issues.append(f"{ses}: 問題の始まりが {len(qs)} 個")
        pages={}
        def pim(pn):
            if pn not in pages: pages[pn]=page_img(doc[pn])[0]
            return pages[pn]
        # 区切りの一覧（症例文も区切り）
        segs=[]
        for i,s in enumerate(st):
            nx=st[i+1] if i+1<len(st) else None
            parts=[]
            H=pim(s["p"]).size[1]
            if nx and nx["p"]==s["p"]: parts.append((s["p"],s["y"]-30,nx["y"]-30))
            else:
                parts.append((s["p"],s["y"]-30,content_bottom(pim(s["p"]))))
                end_p=nx["p"] if nx else len(doc)
                for pn in range(s["p"]+1,end_p+ (1 if nx else 0)):
                    if pn>=len(doc): break
                    Hn=pim(pn).size[1]
                    y1=(nx["y"]-30) if (nx and pn==nx["p"]) else content_bottom(pim(pn))
                    if y1>int(Hn*0.05)+40: parts.append((pn,int(Hn*0.05),y1))
                    if not nx: break
            segs.append((s,parts))
        bes={}
        bp=f"{RAW}/{r}_{ses}b.pdf"
        bdoc=fitz.open(bp) if os.path.exists(bp) else None
        brot={}
        if bdoc:
            bes=figures.bessatsu(bdoc)
            # 横向きに印刷されたページ（心電図など）は、回して読み取る
            used_pages={pg for v in bes.values() for pg,_ in v}
            for pg in range(1,len(bdoc)):
                if pg in used_pages: continue
                im,z=page_img(bdoc[pg],dpi=150)
                if (np.asarray(im)<160).mean()<0.01: continue
                for ang in (-90,90):
                    ws=ocr_words(im.rotate(ang,expand=True),lang="eng",psm="11")
                    nos=[]
                    for i,w in enumerate(ws):
                        m=re.fullmatch(r"N[oO0][\.,]?(\d{1,2})",w["t"])
                        if m: nos.append(int(m.group(1)))
                        elif re.fullmatch(r"N[oO0][\.,]?",w["t"]) and i+1<len(ws) and re.fullmatch(r"\d{1,2}",ws[i+1]["t"]): nos.append(int(ws[i+1]["t"]))
                    nos=[n for n in nos if n not in bes]
                    if nos:
                        bes[nos[0]]=[(pg,bdoc[pg].rect)];brot[pg]=ang;break
        casefig={};pending_case=None
        for s,parts in segs:
            if s.get("case"):
                paths=[]
                for k,(pn,y0,y1) in enumerate(parts):
                    path=f"img/{r}/{ses}case_p{pn}_{s['y']}.webp"
                    if crop_region(pim(pn),max(0,y0),y1,f"{OUT}/{path}"): paths.append(path)
                nums=[int(x) for x in re.findall(r"\d+",s["t"])][:3]
                pending_case=(paths,nums);continue
            n=s["n"];imgs=[]
            for k,(pn,y0,y1) in enumerate(parts):
                path=f"img/{r}/{ses}q{n:03d}"+(f"_{k+1}" if k else "")+".webp"
                if crop_region(pim(pn),max(0,y0),y1,f"{OUT}/{path}"): imgs.append(path)
            if not imgs: issues.append(f"{ses}{n}: 画像なし")
            # 別冊の番号（問題の画像を読み取って探す）
            txt=""
            for pn,y0,y1 in parts:
                im=pim(pn);txt+="".join(w["t"] for w in ocr_words(im.crop((0,max(0,y0),im.size[0],y1)),psm="4"))
            bfig=[]
            if "別冊" in txt or "別" in txt and "No" in txt:
                for m in re.finditer(r"N[oO0][\.,]?\s*([0-9lI]{1,2})",txt):
                    no=int(m.group(1).translate(FUZ))
                    if no in bes:
                        for k,(pg,rect) in enumerate(bes[no]):
                            path=f"img/{r}/{ses}b{no:02d}"+(f"_{k+1}" if len(bes[no])>1 else "")+".webp"
                            if not os.path.exists(f"{OUT}/{path}"): figures.render(bdoc[pg],rect,f"{OUT}/{path}",zoom=2.0,rotate=brot.get(pg,0))
                            if path not in bfig: bfig.append(path)
                    else: issues.append(f"{ses}{n}: 別冊No.{no} が見つからない")
                if not bfig: issues.append(f"{ses}{n}: 別冊の番号を読み取れない")
            a=ans[ses].get(n)
            sets=[sorted(int(c) for c in v) for v in a] if a else []
            two=bool(sets) and all(len(x)==2 for x in sets)
            item={"id":f"{r}{ses}{n}","s":ses,"n":n,"q":"","img":imgs,"c":["1","2","3","4","5"],"a":sets,"two":two}
            if bfig: item["bfig"]=bfig
            if pending_case and pending_case[0]:
                paths,nums=pending_case
                if nums and n in nums or not nums:
                    item["cfig"]=paths
                    item["cs"]=[x for x in nums if x>=n-3] or [n]
                    if nums and n==max(nums): pending_case=None
                else: pending_case=None
            if not sets: item["ex"]=1
            rnd["qs"].append(item)
    if old: rnd["old"]=True
    return rnd,issues
def find_starts_mondai(doc,first_page):
    """第41〜44回：問題番号が「問題N」の形。左端の「問題」で始まる行をすべて集め、順に1〜100を当てる"""
    found=[];xsp={0:[],1:[]};info={}
    for pn in range(first_page,len(doc)):
        im,z=page_img(doc[pn]);W,H=im.size;info[pn]=(W,H,z)
        a=(np.asarray(im)<160).copy();a[:,a.sum(axis=0)>H*0.3]=False
        im2=Image.fromarray(np.where(a,0,255).astype(np.uint8))
        L=[l for l in ocr_lines(im2) if l["y"]<H*0.93]
        for (y0,y1,xl,xr) in text_lines(im):
            if not any(abs(l["y"]-y0)<18 for l in L):
                ws=ocr_words(im.crop((max(0,xl-10),max(0,y0-6),min(W,xl+520),min(H,y1+6))),psm="7")
                t="".join(w["t"] for w in ws).replace(" ","")
                if t: L.append(dict(x=xl,y=y0,y1=y1,x1=xr,t=t,first=t))
        L.sort(key=lambda l:l["y"])
        for l in L:
            t=re.sub(r"^[‘’'\"|\[\]()（）「」.,:;・\-—_~`!*、。°]+","",l["t"])
            if t.startswith("次の文") or (t.startswith("次の") and "答え" in t[:24]):
                if not any(f["p"]==pn and abs(f["y"]-l["y"])<40 for f in found):
                    found.append(dict(case=True,p=pn,y=l["y"],x=l["x"],t=t[:24]))
                continue
            if (re.match(r"^[問間閲聞][題顕頭]",t) or re.match(r"^.[題顕頭]\s*[0-9lIOo]",t)) and l["x"]<W*0.25:   # 「問」は「敵・闘・韻」などに読み違えられることがある
                if not any(f["p"]==pn and abs(f["y"]-l["y"])<40 for f in found):
                    found.append(dict(p=pn,y=l["y"],x=l["x"],t=t[:20]))
    qs=[f for f in found if not f.get("case")]
    # 番号の当て方：上から順に増えていく番号を、読み取った数字となるべく合うように決める（動的計画法）
    # 読み取りの数字は「問題332年後」のように後ろの数字とつながるので、頭からの部分（3・33・332）をどれも候補にする
    def cands(t):
        m=re.match(r"^.?[題顕頭]?\s*([0-9lIOoSsBZ]{1,4})",t)
        if not m: return set()
        s=m.group(1).translate(FUZ)
        return {int(s[:k]) for k in range(1,len(s)+1) if s[:k].isdigit()} if s[0].isdigit() else set()
    C=[cands(f["t"]) for f in qs];K=len(qs);INF=1e9
    if K==0: return found,info
    cost=[[INF]*102 for _ in range(K)];back=[[0]*102 for _ in range(K)]
    for n in range(1,4): cost[0][n]=(0 if n in C[0] else 1)+(n-1)*1.2
    for i in range(1,K):
        for n in range(1,101):
            c0=0 if n in C[i] else 1
            for d in (1,2,3):
                pn=n-d
                if pn>=1 and cost[i-1][pn]+c0+(d-1)*1.2<cost[i][n]: cost[i][n]=cost[i-1][pn]+c0+(d-1)*1.2;back[i][n]=pn
    end=min(range(1,101),key=lambda n:cost[K-1][n]+(100-n)*1.2)
    n=end;keep=[]
    for i in range(K-1,-1,-1):
        qs[i]["n"]=n;n=back[i][n]
    keep=qs
    found=[f for f in found if f.get("case") or f in keep]
    return found,info

if __name__=="__main__":
    for r in [int(x) for x in sys.argv[1:]]:
        rnd,iss=build_round(r,old=r<=46)
        os.makedirs(f"{os.path.dirname(os.path.abspath(__file__))}/work",exist_ok=True)
        json.dump(rnd,open(f"{os.path.dirname(os.path.abspath(__file__))}/work/r{r}.json","w"),ensure_ascii=False)
        print(f"== 第{r}回: {len(rnd['qs'])}問, 別冊 {sum(1 for q in rnd['qs'] if q.get('bfig'))}, 症例 {sum(1 for q in rnd['qs'] if q.get('cfig'))}, 除外 {sum(1 for q in rnd['qs'] if q.get('ex'))}")
        for i in iss: print("   ",i)
