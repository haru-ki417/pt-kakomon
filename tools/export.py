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
    # PDFから取り出すと崩れる分数の式や、図の中の文字が混ざった選択肢を、問題冊子を見て1行の形に直したもの
    MANUAL={
     "47pm3":{"c":["F ＝(a／b) ×W","F ＝(b／a) ×W","F ＝(a／W) ×b","F ＝W／(a ×b)","F ＝a ×b ×W"]},
     "48am69":{"q":"同一平面内に働く力ベクトルF1 とF2 が同じ平面上の点O の回りに作るモーメントM を表す式はどれか。ただし、O からベクトルF1 とF2 の作用線に下ろした垂線の長さをそれぞれa、bとする。",
               "c":["M ＝F1 ＋F2","M ＝aF1 ＋bF2","M ＝(aF1 ＋bF2)／2","M ＝(F1 ＋F2)／(a ＋b)","M ＝(F1＋F2)(a ＋b)"]},
     "48am6":{"c":["ジャンパー膝","鵞足炎","腸脛靱帯炎","シンスプリント","足関節内反捻挫"]},
     "55am61":{"c":["アドレナリン","アルドステロン","アンドロゲン","コルチゾール","ノルアドレナリン"]},
     "55am62":{"q":"骨格筋の筋収縮において筋小胞体から放出されたCa2＋が結合するのはどれか。"},
    }
    for q in d["qs"]:
        if q["id"] in MANUAL:
            for k,v in MANUAL[q["id"]].items(): q[k]=v
            if q["id"] in ("47pm3","48am69"): q["fix"]="分数の式を1行の形に直しています"
        for k in ["q","case"]:
            if q.get(k): q[k]=q[k].replace("Laségue","Lasègue")
        q["c"]=[c.replace("Laségue","Lasègue") for c in q["c"]]
        if q["id"] in ERRATA:
            k,old,new=ERRATA[q["id"]];assert q["c"][k]==old,(q["id"],q["c"][k]);q["c"][k]=new;q["fix"]="正誤表により訂正"
    out={"r":r,"date":date,"src":src_url(r),"qs":d["qs"]}
    if d.get("old"): out["old"]=True      # 第46回以前（出題の区分を確かめられていない回）
    if d.get("scan"): out["scan"]=True    # 問題文を画像で表示する回
    if pas: out["pass"]={"t":pas[0],"tm":pas[1],"j":pas[2],"jm":pas[3]}
    if r==59: out["note"]="午後78問の選択肢1は、厚生労働省の正誤表に従い「幼少期に発症する。」に直しています。"
    js="KAKO.add("+json.dumps(out,ensure_ascii=False,separators=(",",":"))+");\n"
    open(f"{os.path.dirname(HERE)}/data/r{r}.js","w").write("// 第%d回 理学療法士国家試験（出典：厚生労働省ホームページ %s を加工して作成）\n"%(r,src_url(r))+js)
    print(r,len(js)//1024,"KB")
