# 正答PDFを読む。{"am":{1:[[3],[5]]...}} 形式：正解の組み合わせのリスト。空＝採点除外
import pymupdf as fitz,re,sys,json
def parse_ans(pdf):
    d=fitz.open(pdf);toks=[]
    for p in d:
        words=p.get_text("words")   # x0,y0,x1,y1,word,...
        toks+= [(p.number,w[1],w[0],w[4]) for w in words]
    # 行ごとにまとめて、問題番号の右にある数字を拾う
    res={"am":{},"pm":{}}
    keys=[t for t in toks if re.fullmatch(r"(A|B|AM|PM)0*(\d{1,3})",t[3])]
    for k in keys:
        m=re.fullmatch(r"(A|B|AM|PM)0*(\d{1,3})",k[3]);ses="am" if m.group(1) in("A","AM") else "pm";n=int(m.group(2))
        # 同じ行で右側、次の問題番号より左にある数字
        row=[t for t in toks if t[0]==k[0] and abs(t[1]-k[1])<3 and t[2]>k[2]]
        row.sort(key=lambda t:t[2]);vals=[]
        for t in row:
            if re.fullmatch(r"(A|B|AM|PM)0*\d{1,3}",t[3]): break
            if re.fullmatch(r"\d{1,3}",t[3]): vals.append(t[3])
        res[ses][n]=vals
    return res
def to_sets(vals):
    # "12"→{1,2}、"1","5"（別の列）→{1}or{5}の別解…ではなく、列が分かれている場合はそれぞれ正解
    return [sorted(int(c) for c in v) for v in vals]
if __name__=="__main__":
    r=parse_ans(sys.argv[1]);print({k:len(v) for k,v in r.items()})
    for ses in r:
        odd={n:v for n,v in r[ses].items() if len(v)!=1}
        print(ses,"複数/空:",odd)
