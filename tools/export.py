# r{n}.json → pt-kakomon/data/r{n}.js
import json,sys
import os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from meta import META,src_url
for r in [int(x) for x in sys.argv[1:]]:
    d=json.load(open(f"{HERE}/work/r{r}.json"))
    date,pas=META[r]
    # 厚生労働省の正誤表による訂正
    ERRATA={"59pm78":(0,"学童期に発症する。","幼少期に発症する。")}
    for q in d["qs"]:
        if q["id"] in ERRATA:
            k,old,new=ERRATA[q["id"]];assert q["c"][k]==old,(q["id"],q["c"][k]);q["c"][k]=new;q["fix"]="正誤表により訂正"
    out={"r":r,"date":date,"src":src_url(r),"qs":d["qs"]}
    if pas: out["pass"]={"t":pas[0],"tm":pas[1],"j":pas[2],"jm":pas[3]}
    if r==59: out["note"]="午後78問の選択肢1は、厚生労働省の正誤表に従い「幼少期に発症する。」に直しています。"
    js="KAKO.add("+json.dumps(out,ensure_ascii=False,separators=(",",":"))+");\n"
    open(f"{os.path.dirname(HERE)}/data/r{r}.js","w").write("// 第%d回 理学療法士国家試験（出典：厚生労働省ホームページ %s を加工して作成）\n"%(r,src_url(r))+js)
    print(r,len(js)//1024,"KB")
