# スキャンの回の別冊：番号（No.）の読み取りが確かでないので、別冊のページをすべて画像にし、
# 別冊を使う問題（問題文に「別冊」とある）から、別冊全体をめくって見られるようにする（各ページの図の上に No. が印刷されている）
import sys,os,re,json,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scan import *
WORK=os.path.join(os.path.dirname(os.path.abspath(__file__)),"work")
for r in [int(x) for x in sys.argv[1:]]:
    d=json.load(open(f"{WORK}/r{r}.json"))
    for ses in ["am","pm"]:
        for f in set(glob.glob(f"{OUT}/img/{r}/{ses}b*.webp")): os.remove(f)
        fn=f"{RAW}/{r}_{ses}b.pdf";pages=[]
        if os.path.exists(fn):
            bd=fitz.open(fn)
            for pg in range(1,len(bd)):
                im,z=page_img(bd[pg],dpi=150);W,H=im.size
                a=np.asarray(im)<150
                if a[int(H*0.05):int(H*0.9)].mean()<0.004: continue   # 白紙・「余白」のページ
                # 横向きのページ：横書きでは「No」が読めず、回すと読めるなら回す
                def has_no(x): return any(re.match(r"N[oO0][\.,]?",w["t"]) for w in ocr_words(x,lang="eng",psm="11"))
                if not has_no(im):
                    for ang in (-90,90):
                        if has_no(im.rotate(ang,expand=True)): im=im.rotate(ang,expand=True);break
                path=f"img/{r}/{ses}book_{len(pages)+1:02d}.webp"
                b=ink_bounds(np.asarray(im)<200)
                if b: im=im.crop((max(0,b[0]-20),max(0,b[1]-20),min(im.width,b[2]+20),min(im.height,b[3]+20)))
                if im.width>1100: im=im.resize((1100,int(im.height*1100/im.width)),Image.LANCZOS)
                im.save(f"{OUT}/{path}","WEBP",quality=62,method=6);pages.append(path)
        n=0
        for q in d["qs"]:
            if q["s"]!=ses: continue
            q.pop("bfig",None)
            if not pages: continue
            txt="".join(w["t"] for f in q["img"]+q.get("cfig",[]) for w in ocr_words(Image.open(f"{OUT}/{f}").convert("L"),psm="4"))
            if re.search(r"冊|N[oO0][\.,]\s*[0-9lI]",txt): q["book"]=pages;n+=1
            else: q.pop("book",None)
        print(r,ses,"別冊",len(pages),"ページ, 使う問題",n)
    json.dump(d,open(f"{WORK}/r{r}.json","w"),ensure_ascii=False)
