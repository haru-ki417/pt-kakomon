# スマホ幅のブラウザーで動かす検査：python3 tests/smoke.py（CHROME_PATH で Chrome の場所を指定できる）
import functools, http.server, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.join(os.path.dirname(__file__), "..")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(H, directory=ROOT)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
ng = 0
def check(ok, msg):
    global ng
    print(("  OK  " if ok else "  NG  ") + msg); ng += 0 if ok else 1
with sync_playwright() as p:
    kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
    b = p.chromium.launch(**kw)
    pg = b.new_context(viewport={"width": 390, "height": 844}).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(f"http://127.0.0.1:{port}/")
    check(pg.locator("#home .stats").count() == 1, "ホームが出る")
    pg.click(".tab[data-v=rounds]")
    check(pg.locator("#rounds .trow").count() == pg.evaluate("KAKO.rounds.length"), "回の一覧にすべての回が出る")
    pg.locator("#rounds .trow").first.click()
    check(pg.locator("#round .qg").count() == 200, "回の画面に200問のます目が出る")
    pg.evaluate("startRound(61,'am',4)")
    check(pg.locator("#quiz .case").count() == 1 and pg.locator("#quiz .figbtn img").count() >= 1, "症例文と図が出る")
    pg.click("#chs .choice[data-i='1']")
    check(pg.locator("#after .exp.ok").count() == 1, "正解の答え合わせが出る（第61回午前4の正答は1）")
    pg.evaluate("startRound(61,'am',11)")
    pg.click("#chs .choice[data-i='1']"); pg.click("#chs .choice[data-i='2']")
    check(pg.locator("#judge").is_enabled(), "2つ選ぶ問題は2つ選ぶと答え合わせできる")
    pg.evaluate("startRound(61,'am',20)"); pg.click("#chs .choice[data-i='1']")
    check("採点除外" in pg.inner_text("#after"), "採点除外の問題はそう表示する")
    pg.evaluate("void examStart(60,'pm')")
    check(pg.locator("#mtime").inner_text().startswith("160:"), "本番形式は160分から始まる")
    pg.evaluate("for(let i=0;i<100;i++){S.cur.idx=i;const q=examQs()[i];if(q.a.length){examPick(q.a[0][0]);if(q.two)examPick(q.a[0][1]);}}")
    pg.evaluate("examFinish(false,true)")
    mx = pg.evaluate("S.exams[S.exams.length-1]")
    check(mx["score"] == mx["max"] and mx["max"] == 140 - pg.evaluate("KAKO.rounds.find(r=>r.r===60).qs.filter(q=>q.s==='pm'&&q.ex).reduce((a,q)=>a+(q.n<=20?3:1),0)"), "全問正解で満点、採点除外は満点から引く")
    pg.reload()
    check(pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('ptkakomon_v1')).ans).length") >= 100, "解いた記録が保存される")
    check(pg.evaluate("localStorage.getItem('ptkokushi_v1')") is None, "理学療法士国試アプリの記録には触れない")
    pg.evaluate("void examStart(59,'am')"); pg.evaluate("void examFinish()")
    check(pg.locator(".ask").count() == 1, "未解答があると採点の前に確かめる")
    pg.click(".ask [data-v='1']")
    check("の結果" in pg.inner_text("#exam"), "確かめたあと採点結果が出る")
    pg.click(".tab[data-v=about]")
    check("出典" in pg.inner_text("#about") and "厚生労働省" in pg.inner_text("#about"), "出典を表示する")
    check(not errs, "エラーが出ない " + "; ".join(errs))
    b.close()
srv.shutdown()
print("すべて OK" if not ng else f"{ng}件 NG"); sys.exit(1 if ng else 0)
