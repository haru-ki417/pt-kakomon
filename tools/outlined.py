# 文字の代わりに図形で描かれた字（外字）を探す：文字の行の中にある、字と同じくらいの大きさの図形のかたまり
import pymupdf as fitz,sys,figures
def find(pdf):
    d=fitz.open(pdf);hits=[]
    for p in d:
        lines=[]
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines",[]):
                if "".join(s["text"] for s in l["spans"]).strip(): lines.append((fitz.Rect(l["bbox"]),l["spans"][0]["size"]))
        ds=[fitz.Rect(x["rect"]) for x in p.get_drawings() if x.get("fill") is not None and (x.get("fill") or (1,1,1))!=(1,1,1)]
        ds+=[fitz.Rect(i["bbox"]) for i in p.get_image_info() if fitz.Rect(i["bbox"]).height<20 and fitz.Rect(i["bbox"]).width<20]
        for c in figures.clusters(ds,gap=1.5):
            for (lr,sz) in lines:
                if sz*0.55<=c.height<=sz*1.3 and sz*0.3<=c.width<=sz*1.4 and abs((c.y0+c.y1)/2-(lr.y0+lr.y1)/2)<sz*0.5 and lr.x0-sz*1.5<=c.x0<=lr.x1+sz*1.5:
                    hits.append((p.number,[round(v) for v in c]));break
    return hits
if __name__=="__main__":
    for f in sys.argv[1:]:
        h=find(f);print(f,len(h),h[:20])
