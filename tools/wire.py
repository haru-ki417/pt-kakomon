# data/r*.js を index.html の <script> と sw.js の事前キャッシュ一覧に、新しい回から順に書き込む
import os,re,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rs=sorted((int(re.search(r"r(\d+)\.js",f).group(1)) for f in glob.glob(f"{ROOT}/data/r*.js")),reverse=True)
h=open(f"{ROOT}/index.html").read()
tags="\n".join(f'<script src="data/r{r}.js"></script>' for r in rs)
h=re.sub(r'(<script src="data/r\d+\.js"></script>\n?)+',tags+"\n",h)
open(f"{ROOT}/index.html","w").write(h)
s=open(f"{ROOT}/sw.js").read()
s=re.sub(r'(\s*)("\./data/r\d+\.js",\s*)+',lambda m:m.group(1)+" ".join(f'"./data/r{r}.js",' for r in rs)+" ",s,count=1)
open(f"{ROOT}/sw.js","w").write(s)
print(rs)
