# 文字のある回をまとめてデータにする
import sys,os,re,json
sys.path.insert(0,os.path.dirname(__file__))
import parse,figures,answers,pymupdf as fitz
HERE=os.path.dirname(os.path.abspath(__file__))
RAW=os.environ.get("MHLW_RAW",os.path.join(HERE,"raw")); OUT=os.path.dirname(HERE); WORK=os.path.join(HERE,"work")
BREF=re.compile(r"別冊\s*No\.\s*(\d+)(?:\s*[、，,・]\s*(\d+))?")
def build(r):
    ans=answers.parse_ans(f"{RAW}/{r}_ans.pdf")
    rnd={"r":r,"qs":[]};issues=[]
    for ses in ["am","pm"]:
        d,L,qs=parse.parse(f"{RAW}/{r}_{ses}.pdf")
        if len(qs)!=100: issues.append(f"{ses}: 問題数 {len(qs)}")
        regs=figures.question_regions(d,qs)
        bes={}
        # 第47回は厚生労働省のファイル名の午前・午後の別冊が入れ替わっている（中身の表紙で確認）
        bp=f"{RAW}/{r}_{({'am':'pm','pm':'am'}[ses] if r==47 else ses)}b.pdf"
        bdoc=fitz.open(bp) if os.path.exists(bp) else None
        if bdoc: bes=figures.bessatsu(bdoc)
        casefig={};done_b=set()
        for q in qs:
            n=q["n"];base=f"img/{r}/{ses}{n:03d}"
            figs=[]
            sz=figures.crop_question(d,regs,n,f"{OUT}/{base}.webp")
            if sz: figs+= [f"{base}.webp"] if len(sz)==1 else [f"{base}_{k+1}.webp" for k in range(len(sz))]
            if f"case{n}" in regs:
                cz=figures.crop_question(d,regs,f"case{n}",f"{OUT}/img/{r}/{ses}case{n:03d}.webp")
                if cz: casefig[tuple(q["caseset"])]= [f"img/{r}/{ses}case{n:03d}.webp"] if len(cz)==1 else [f"img/{r}/{ses}case{n:03d}_{k+1}.webp" for k in range(len(cz))]
            # 別冊
            bfig=[]
            for m in BREF.finditer((q.get("case") or "")+q["stem"]):
                for no in [x for x in m.groups() if x]:
                    no=int(no)
                    if no in bes:
                        for k,(pg,rect) in enumerate(bes[no]):
                            path=f"img/{r}/{ses}b{no:02d}" + (f"_{k+1}" if len(bes[no])>1 else "")+".webp"
                            if path not in done_b: figures.render(bdoc[pg],rect,f"{OUT}/{path}",zoom=2.0,rotate=figures.page_rot(bdoc[pg]));done_b.add(path)
                            if path not in bfig: bfig.append(path)
                    else: issues.append(f"{ses}{n}: 別冊No.{no} が見つからない")
            a=ans[ses].get(n)
            sets=[sorted(int(c) for c in v) for v in a] if a else []
            if figs or bfig:
                mm=list(re.finditer(r"。",q["stem"]))
                if mm and "。" not in q["stem"][mm[-1].end():] and q["stem"][mm[-1].end():].strip(): q["stem"]=q["stem"][:mm[-1].end()]
            two=bool(re.search(r"2\s*つ選べ",q["stem"]))
            choices=q["choices"]
            if not choices and figs: choices=["1","2","3","4","5"];q["figchoice"]=True
            item={"id":f"{r}{ses}{n}","s":ses,"n":n,"q":q["stem"],"c":choices,"a":sets,"two":two}
            if q.get("case"): item["case"]=q["case"];item["cs"]=q["caseset"]
            if figs: item["fig"]=figs
            if bfig: item["bfig"]=bfig
            if not sets: item["ex"]=1           # 採点除外
            if len(choices)!=5: issues.append(f"{ses}{n}: 選択肢 {len(choices)}")
            if re.search(r"(?<![電波意])図(?![れるらり版])",q["stem"]+(q.get("case") or "")) and not figs and not bfig and not q.get("case"): issues.append(f"{ses}{n}: 図の記述があるが図が見つからない")
            for s in sets:
                if two and len(s)!=2: issues.append(f"{ses}{n}: 2つ選べだが正答 {s}")
                if not two and len(s)!=1: issues.append(f"{ses}{n}: 1つ選べだが正答 {s}")
            rnd["qs"].append(item)
        for it in rnd["qs"]:
            if it["s"]==ses and it.get("cs") and tuple(it["cs"]) in casefig: it["cfig"]=casefig[tuple(it["cs"])]
    return rnd,issues
if __name__=="__main__":
    for r in [int(x) for x in sys.argv[1:]]:
        rnd,iss=build(r)
        os.makedirs(f"{OUT}/data",exist_ok=True)
        os.makedirs(WORK,exist_ok=True);json.dump(rnd,open(f"{WORK}/r{r}.json","w"),ensure_ascii=False)
        print(f"== 第{r}回: {len(rnd['qs'])}問, 図 {sum(1 for q in rnd['qs'] if q.get('fig'))}, 別冊 {sum(1 for q in rnd['qs'] if q.get('bfig'))}, 除外 {sum(1 for q in rnd['qs'] if q.get('ex'))}")
        for i in iss: print("   ",i)
