// 理学療法士国家試験 過去問アプリ
// 問題は厚生労働省が公開している国家試験の問題と正答（data/r**.js）。解説は独自に作成（data/e**.js）
"use strict";
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const KEY = "ptkakomon_v1";          // 理学療法士国試アプリ（ptkokushi_v1）とは別の保存名
const SES = { am: "午前", pm: "午後" };
const EXAM_MIN = 160;                 // 1回分（午前または午後）の試験時間（分）

// ---------- 保存 ----------
let S = { ans: {}, exams: [], cur: null, marks: {} };
try { const s = JSON.parse(localStorage.getItem(KEY) || "null"); if (s) S = Object.assign(S, s); } catch (e) {}
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }

// ---------- 問題 ----------
const ALL = [];
const BYID = {};
KAKO.rounds.forEach(R => R.qs.forEach(q => { q.r = R.r; q.R = R; ALL.push(q); BYID[q.id] = q; }));
// 区分：各回の午前・午後とも 1〜20 が実地問題（1問3点）、21〜50 が理学療法の専門問題、51〜100 が専門基礎（共通問題）
const kind = q => q.n <= 20 ? "jit" : q.n <= 50 ? "pt" : "base";
const KIND = { jit: "実地問題", pt: "専門（理学療法）", base: "専門基礎" };
const pts = q => kind(q) === "jit" ? 3 : 1;
const label = q => `第${q.r}回 ${SES[q.s]} ${q.n}`;

function isRight(q, picks) {
  if (q.ex) return null;                       // 採点除外
  const p = [...picks].sort((a, b) => a - b).join(",");
  return q.a.some(set => set.join(",") === p);
}
function need(q) { return q.two ? 2 : 1; }
function record(q, ok) {
  const a = S.ans[q.id] || (S.ans[q.id] = { n: 0, c: 0, last: 0 });
  a.n++; if (ok) a.c++; a.last = ok ? 1 : -1; a.t = Date.now();
}
function stats(qs) {
  let done = 0, right = 0;
  qs.forEach(q => { const a = S.ans[q.id]; if (a) { done++; if (a.last > 0) right++; } });
  return { done, right, all: qs.length, rate: done ? Math.round(right / done * 100) : null };
}

// ---------- 画面の切り替え ----------
const VIEWS = ["home", "rounds", "round", "quiz", "exam", "about"];
function go(v, keep) {
  VIEWS.forEach(x => $(x).classList.toggle("hide", x !== v));
  document.querySelectorAll(".tab").forEach(t => t.classList.toggle("on", t.dataset.v === v || (v === "round" && t.dataset.v === "rounds")));
  document.body.classList.toggle("exam", v === "exam");
  if (!keep) window.scrollTo(0, 0);
  ({ home, rounds, about }[v] || (() => {}))();
}
document.querySelectorAll(".tab").forEach(t => t.onclick = () => go(t.dataset.v));

// ---------- ホーム ----------
function home() {
  const st = stats(ALL);
  const wrong = ALL.filter(q => S.ans[q.id] && S.ans[q.id].last < 0 && !q.ex);
  const marked = ALL.filter(q => S.marks[q.id]);
  const resume = S.cur && S.cur.mode === "exam" ? S.cur : null;
  const byKind = k => stats(ALL.filter(q => kind(q) === k));
  let h = `<section class="hero-k">
    <p class="k-lead">厚生労働省が公開している本物の過去問を、本番と同じ形で解けます。</p>
    <dl class="stats">
      <div><dt>解いた問題</dt><dd class="num">${st.done}<small>/${st.all}</small></dd></div>
      <div><dt>正答率</dt><dd class="num">${st.rate ?? "—"}<small>${st.rate == null ? "" : "%"}</small></dd></div>
      <div><dt>収録</dt><dd class="num">${KAKO.rounds.length}<small>回分</small></dd></div>
    </dl></section>`;
  if (resume) h += `<section class="card"><div class="sec-h"><h2>本番形式の続き</h2></div>
    <p class="hint">第${resume.r}回 ${SES[resume.s]}。残り時間 ${fmtTime(resume.left)}</p>
    <button class="big" onclick="examResume()">続きから解く</button></section>`;
  h += `<section class="card"><div class="sec-h"><h2>解き直す</h2></div><div class="list">
    <button class="li" onclick="startSet('wrong')" ${wrong.length ? "" : "disabled"}><span>前回まちがえた問題<small>正解するとこの一覧から外れます</small></span><span class="li-n num">${wrong.length}</span></button>
    <button class="li" onclick="startSet('mark')" ${marked.length ? "" : "disabled"}><span>あとで見る印をつけた問題<small>問題の右上の「印」で追加</small></span><span class="li-n num">${marked.length}</span></button>
    <button class="li" onclick="startSet('new')"><span>まだ解いていない問題から20問<small>新しい回から順に出します</small></span></button>
    <button class="li" onclick="startSet('rand')"><span>全部の回からランダムに20問</span></button>
  </div></section>`;
  h += `<section class="card"><div class="sec-h"><h2>区分で解く</h2><span class="hint">各回の午前・午後</span></div><div class="list">` +
    ["jit", "pt", "base"].map(k => { const s = byKind(k); return `<button class="li" onclick="startSet('k:${k}')"><span>${KIND[k]}<small>${k === "jit" ? "1〜20問（1問3点）" : k === "pt" ? "21〜50問" : "51〜100問（作業療法士と共通）"}・正答率 ${s.rate ?? "—"}${s.rate == null ? "" : "%"}</small></span><span class="li-n num">${s.done}/${s.all}</span></button>`; }).join("") +
    `</div><p class="hint">ランダムに20問ずつ出します。</p></section>`;
  h += `<section class="card"><div class="sec-h"><h2>回ごとに解く</h2></div>
    <p class="hint">本番と同じ100問・160分の形式と、1問ずつ答え合わせする練習ができます。</p>
    <button class="big sec" onclick="go('rounds')">回の一覧を開く</button></section>`;
  $("home").innerHTML = h;
}

// ---------- 回の一覧 ----------
function rounds() {
  let h = `<div class="sec-h"><h2>回ごと</h2><span class="hint">新しい回から</span></div>`;
  h += KAKO.rounds.map(R => {
    const st = stats(R.qs);
    const d = new Date(R.date);
    const best = S.exams.filter(e => e.r === R.r);
    return `<button class="trow" onclick="openRound(${R.r})"><span class="tname">第${R.r}回<small>${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 実施${best.length ? `・本番形式 ${best.length}回` : ""}</small></span>
      <span class="rprog"><span class="num">${st.done}<small>/${st.all}</small></span><i style="width:${Math.round(st.done / st.all * 100)}%"></i></span></button>`;
  }).join("");
  h += `<p class="hint">いま収録しているのは ${KAKO.rounds.map(R => "第" + R.r + "回").join("・")} です。ほかの回（第41〜61回）も順に追加します。</p>`;
  $("rounds").innerHTML = h;
}

// ---------- 回の画面 ----------
function openRound(r) {
  const R = KAKO.rounds.find(x => x.r === r);
  const d = new Date(R.date);
  const P = R.pass;
  let h = `<button class="link" onclick="go('rounds')">← 回の一覧</button>
    <div class="sec-h"><h2>第${R.r}回 理学療法士国家試験</h2></div>
    <p class="hint">${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 実施。${P ? `合格基準は総得点 ${P.t}点以上（${P.tm}点満点）かつ実地問題 ${P.j}点以上（${P.jm}点満点）。` : "合格基準は総得点・実地問題ともおよそ6割と3割強が目安です。"}</p>
    ${R.note ? `<p class="note">${esc(R.note)}</p>` : ""}`;
  ["am", "pm"].forEach(s => {
    const qs = R.qs.filter(q => q.s === s);
    const st = stats(qs);
    const ex = S.exams.filter(e => e.r === r && e.s === s);
    const last = ex[ex.length - 1];
    h += `<section class="card"><div class="sec-h"><h2>${SES[s]}</h2><span class="num">${st.done}<small>/100</small></span></div>
      <div class="bar"><i style="width:${st.done}%"></i></div>
      ${last ? `<p class="hint">前回の本番形式：${last.score}点／${last.max}点（${Math.round(last.score / last.max * 100)}%）</p>` : ""}
      <div class="row"><button class="big" onclick="examStart(${r},'${s}')">本番形式で解く</button><button class="big sec" onclick="startRound(${r},'${s}')">1問ずつ練習</button></div>
      <div class="qgrid">${qs.map(q => { const a = S.ans[q.id]; return `<button class="qg ${q.ex ? "ex" : a ? (a.last > 0 ? "ok" : "ng") : ""}" onclick="startRound(${r},'${s}',${q.n})" aria-label="${q.n}問">${q.n}</button>`; }).join("")}</div>
    </section>`;
  });
  if (S.exams.some(e => e.r === r)) {
    h += `<section class="card"><div class="sec-h"><h2>本番形式の記録</h2></div>` + S.exams.filter(e => e.r === r).slice(-8).reverse().map(e => {
      const dd = new Date(e.d);
      return `<div class="hist"><span>${SES[e.s]}・${dd.getMonth() + 1}/${dd.getDate()}</span><span class="num">${e.score}<small>/${e.max}</small></span><span class="small">実地 ${e.j}/${e.jm}</span></div>`;
    }).join("") + `</section>`;
  }
  h += `<p class="small src">出典：厚生労働省ホームページ「第${R.r}回理学療法士国家試験、第${R.r}回作業療法士国家試験の問題および正答について」（<a href="${R.src}" target="_blank" rel="noopener">${R.src}</a>）を加工して作成</p>`;
  $("round").innerHTML = h;
  go("round");
}

// ---------- 練習（1問ずつ） ----------
let Q = null;   // {list, i, picks, done, back}
function shuffle(a) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1));[a[i], a[j]] = [a[j], a[i]]; } return a; }
function startRound(r, s, n) {
  const qs = KAKO.rounds.find(x => x.r === r).qs.filter(q => q.s === s);
  Q = { list: qs.map(q => q.id), i: n ? n - 1 : 0, back: () => openRound(r), title: `第${r}回 ${SES[s]}` };
  showQ();
}
function startSet(kindName) {
  let pool;
  if (kindName === "wrong") pool = ALL.filter(q => S.ans[q.id] && S.ans[q.id].last < 0 && !q.ex);
  else if (kindName === "mark") pool = ALL.filter(q => S.marks[q.id]);
  else if (kindName === "new") pool = ALL.filter(q => !S.ans[q.id]).slice(0, 20);
  else if (kindName === "rand") pool = shuffle(ALL).slice(0, 20);
  else if (kindName.startsWith("k:")) pool = shuffle(ALL.filter(q => kind(q) === kindName.slice(2))).slice(0, 20);
  if (!pool.length) return;
  // 症例の続き問題（4、5の問いなど）は、前の問題のすぐ後に並べる
  Q = { list: withCase(pool).map(q => q.id), i: 0, back: () => go("home"), title: { wrong: "まちがえた問題", mark: "印をつけた問題", new: "まだ解いていない問題", rand: "ランダム20問" }[kindName] || KIND[kindName.slice(2)] };
  showQ();
}
function withCase(pool) {
  const out = [], seen = new Set();
  pool.forEach(q => {
    const group = q.cs ? q.cs.map(n => q.R.qs.find(x => x.s === q.s && x.n === n)).filter(Boolean) : [q];
    group.forEach(x => { if (!seen.has(x.id)) { seen.add(x.id); out.push(x); } });
  });
  return out;
}
function figs(q) {
  const list = [...(q.cfig || []), ...(q.fig || []), ...(q.bfig || [])];
  if (!list.length) return "";
  return `<div class="figs">${list.map(f => `<button class="figbtn" onclick="zoom('${f}')" aria-label="図を拡大"><img src="${f}" loading="lazy" alt="問題の図${/b\d/.test(f.split("/").pop()) ? "（別冊）" : ""}"></button>`).join("")}</div>`;
}
function qHead(q) {
  const tags = [KIND[kind(q)], q.two ? "2つ選ぶ" : "", q.ex ? "採点除外" : ""].filter(Boolean);
  return `<div class="meta"><span>${esc(label(q))}${tags.map(t => `<span class="tag ${t === "採点除外" ? "" : "g"}">${t}</span>`).join("")}</span><button class="mark ${S.marks[q.id] ? "on" : ""}" onclick="toggleMark('${q.id}')">${S.marks[q.id] ? "印あり" : "印"}</button></div>`;
}
function qBody(q) {
  let h = "";
  if (q.case) h += `<div class="case"><p class="case-h">次の文により、${q.cs.join("、")}の問いに答えよ。</p><p>${esc(q.case).replace(/\n/g, "<br>")}</p></div>`;
  h += `<p class="qtext">${esc(q.q).replace(/\n/g, "<br>")}</p>` + figs(q);
  return h;
}
function showQ() {
  const q = BYID[Q.list[Q.i]];
  Q.picks = []; Q.done = false;
  let h = `<div class="qtop"><button class="link" onclick="Q.back()">← 終わる</button><span class="small num">${Q.i + 1} / ${Q.list.length}</span></div>`;
  h += `<div class="bar"><i style="width:${(Q.i) / Q.list.length * 100}%"></i></div>`;
  h += qHead(q) + qBody(q);
  h += `<div id="chs">${q.c.map((c, i) => `<button class="choice" data-i="${i + 1}" onclick="pick(${i + 1})"><span class="no">${i + 1}</span><span>${esc(c)}</span></button>`).join("")}</div>`;
  h += `<div id="after"></div>`;
  h += q.two ? `<button class="big" id="judge" onclick="judge()" disabled>2つ選んで答え合わせ</button>` : "";
  $("quiz").innerHTML = h;
  JPW.wrap($("quiz"));
  go("quiz");
}
function pick(i) {
  if (Q.done) return;
  const q = BYID[Q.list[Q.i]];
  if (q.two) {
    Q.picks = Q.picks.includes(i) ? Q.picks.filter(x => x !== i) : Q.picks.length < 2 ? [...Q.picks, i] : Q.picks;
    document.querySelectorAll("#chs .choice").forEach(b => b.classList.toggle("sel", Q.picks.includes(+b.dataset.i)));
    $("judge").disabled = Q.picks.length !== 2;
  } else { Q.picks = [i]; judge(); }
}
function answerText(q) {
  if (q.ex) return "この問題は採点から除外されました（正解なし）。";
  return q.a.map(s => s.join(" と ")).join("、または ");
}
function judge() {
  const q = BYID[Q.list[Q.i]];
  Q.done = true;
  const ok = isRight(q, Q.picks);
  if (ok !== null) record(q, ok);
  save();
  const okSet = new Set(q.a.flat());
  document.querySelectorAll("#chs .choice").forEach(b => {
    const i = +b.dataset.i; b.disabled = true;
    if (okSet.has(i)) b.classList.add("ok"); else if (Q.picks.includes(i)) b.classList.add("ng");
  });
  if ($("judge")) $("judge").remove();
  const ex = KAKO.exp[q.id];
  $("after").innerHTML = `<div class="exp ${ok === false ? "ng" : "ok"}"><b class="v">${ok === null ? "採点除外の問題" : ok ? "正解" : "不正解"}</b>
    <p class="ans">正答：${esc(answerText(q))}${q.a.length > 1 && !q.ex ? "（複数の正答が認められました）" : ""}</p>
    ${ex ? `<div class="kaisetsu">${ex}</div>` : `<p class="small">解説は準備中です。新しい回から順に追加しています。</p>`}</div>
    <button class="big" onclick="nextQ()">${Q.i + 1 < Q.list.length ? "次の問題" : "おわる"}</button>`;
  JPW.wrap($("after"));
}
function nextQ() {
  if (Q.i + 1 < Q.list.length) { Q.i++; showQ(); }
  else { const n = Q.list.length, right = Q.list.filter(id => S.ans[id] && S.ans[id].last > 0).length; alertDone(n, right); }
}
function alertDone(n, right) {
  $("quiz").innerHTML = `<div class="card done"><div class="sec-h"><h2>${esc(Q.title)}</h2></div><p class="score">${right}<small>/${n}</small></p><p class="hint">正解した数（採点除外の問題は数えません）</p><button class="big" onclick="Q.back()">もどる</button></div>`;
}
function toggleMark(id) {
  if (S.marks[id]) delete S.marks[id]; else S.marks[id] = 1;
  save();
  document.querySelectorAll(".mark").forEach(b => { b.classList.toggle("on", !!S.marks[id]); b.textContent = S.marks[id] ? "印あり" : "印"; });
}

// ---------- 本番形式（100問・160分） ----------
let TIMER = null;
const fmtTime = sec => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;
function examStart(r, s) {
  if (S.cur && S.cur.mode === "exam" && !confirm("途中の本番形式があります。新しく始めると途中の分は消えます。始めますか？")) return;
  S.cur = { mode: "exam", r, s, picks: {}, idx: 0, left: EXAM_MIN * 60, started: Date.now() };
  save(); examResume();
}
function examResume() {
  go("exam");
  clearInterval(TIMER);
  TIMER = setInterval(() => {
    if (!S.cur) { clearInterval(TIMER); return; }
    S.cur.left = Math.max(0, S.cur.left - 1);
    const t = $("mtime"); if (t) { t.textContent = fmtTime(S.cur.left); t.classList.toggle("warn", S.cur.left < 600); }
    if (S.cur.left % 15 === 0) save();
    if (S.cur.left === 0) { clearInterval(TIMER); examFinish(true); }
  }, 1000);
  examRender();
}
function examQs() { return KAKO.rounds.find(x => x.r === S.cur.r).qs.filter(q => q.s === S.cur.s); }
function examRender(showPal) {
  const C = S.cur, qs = examQs(), q = qs[C.idx], picks = C.picks[q.n] || [];
  const done = Object.keys(C.picks).filter(n => (C.picks[n] || []).length).length;
  let h = `<div class="mhead"><span class="small">第${C.r}回 ${SES[C.s]}・${done}/100 解答</span><span id="mtime" class="mtime">${fmtTime(C.left)}</span></div>`;
  if (showPal) h += `<div class="pal">${qs.map((x, i) => `<button class="${(C.picks[x.n] || []).length ? "done" : ""} ${i === C.idx ? "cur" : ""}" onclick="S.cur.idx=${i};examRender()">${x.n}</button>`).join("")}</div>`;
  h += qHead(q).replace(/<button class="mark[^]*?<\/button>/, "") + qBody(q);
  h += `<div id="chs">${q.c.map((c, i) => `<button class="choice ${picks.includes(i + 1) ? "sel" : ""}" onclick="examPick(${i + 1})"><span class="no">${i + 1}</span><span>${esc(c)}</span></button>`).join("")}</div>`;
  h += `<div class="row"><button class="big sec" onclick="examMove(-1)" ${C.idx === 0 ? "disabled" : ""}>前へ</button><button class="big sec" onclick="examRender(${!showPal})">${showPal ? "一覧を閉じる" : "問題の一覧"}</button><button class="big sec" onclick="examMove(1)" ${C.idx === 99 ? "disabled" : ""}>次へ</button></div>`;
  h += `<button class="big" onclick="examFinish()">解答を終えて採点する</button><button class="link" onclick="examQuit()">中断してホームへ（続きは後で）</button>`;
  $("exam").innerHTML = h;
  JPW.wrap($("exam"));
}
function examPick(i) {
  const C = S.cur, q = examQs()[C.idx];
  let p = C.picks[q.n] || [];
  if (q.two) p = p.includes(i) ? p.filter(x => x !== i) : p.length < 2 ? [...p, i] : [p[1], i];
  else p = p.includes(i) ? [] : [i];
  C.picks[q.n] = p; save(); examRender();
}
function examMove(d) { S.cur.idx = Math.min(99, Math.max(0, S.cur.idx + d)); examRender(); window.scrollTo(0, 0); }
function examQuit() { clearInterval(TIMER); save(); go("home"); }
function examFinish(timeUp) {
  const C = S.cur, qs = examQs();
  const blank = qs.filter(q => !(C.picks[q.n] || []).length).length;
  if (!timeUp && blank && !confirm(`まだ答えていない問題が ${blank}問 あります。採点しますか？`)) return;
  clearInterval(TIMER);
  let score = 0, max = 0, j = 0, jm = 0;
  const res = qs.map(q => {
    const p = C.picks[q.n] || [];
    const ok = isRight(q, p);
    if (ok !== null) { max += pts(q); if (kind(q) === "jit") jm += 3; if (ok) { score += pts(q); if (kind(q) === "jit") j += 3; } record(q, ok); }
    return { q, p, ok };
  });
  S.exams.push({ r: C.r, s: C.s, score, max, j, jm, d: Date.now(), time: EXAM_MIN * 60 - C.left });
  S.cur = null; save();
  const rate = Math.round(score / max * 100);
  let h = `<div class="card done"><div class="sec-h"><h2>第${C.r}回 ${SES[C.s]}の結果</h2></div>
    <p class="score">${score}<small>/${max}点</small></p>
    <p class="hint center">得点率 ${rate}%・実地問題 ${j}/${jm}点。${timeUp ? "時間切れで採点しました。" : ""}</p>
    <p class="note">合格基準は午前・午後を合わせて決まります（例：第61回は総得点 6割・実地問題 約35%）。1回分の得点率がおよそ6割を超えていれば合格ラインの目安です。</p>
    <button class="big" onclick="openRound(${C.r})">回の画面へ</button></div>
    <div class="sec-h"><h2>答え合わせ</h2><span class="hint">まちがえた問題から</span></div>`;
  res.sort((a, b) => (a.ok === false ? 0 : 1) - (b.ok === false ? 0 : 1) || a.q.n - b.q.n);
  h += res.map(({ q, p, ok }) => `<details class="rev ${ok === false ? "ng" : "ok"}"><summary>${q.n}問 ${ok === null ? "採点除外" : ok ? "正解" : "不正解"}<span class="small">（あなたの解答：${p.length ? p.join("・") : "なし"}／正答：${esc(answerText(q))}）</span></summary>
    ${qBody(q)}<ol class="revc">${q.c.map((c, i) => `<li class="${q.a.flat().includes(i + 1) ? "okc" : p.includes(i + 1) ? "ngc" : ""}">${esc(c)}</li>`).join("")}</ol>
    ${KAKO.exp[q.id] ? `<div class="kaisetsu">${KAKO.exp[q.id]}</div>` : ""}</details>`).join("");
  $("exam").innerHTML = h;
  document.body.classList.remove("exam");
  JPW.wrap($("exam"));
  window.scrollTo(0, 0);
}

// ---------- 図の拡大 ----------
function zoom(src) { const z = $("zoom"); z.querySelector("img").src = src; z.classList.remove("hide"); }
$("zoom").onclick = e => { if (e.target.closest(".zclose") || e.target === $("zoom")) $("zoom").classList.add("hide"); };

// ---------- 情報 ----------
function about() {
  const n = ALL.length, ex = Object.keys(KAKO.exp).length;
  $("about").innerHTML = `<div class="sec-h"><h2>このアプリについて</h2></div>
  <section class="card"><h3>収録している問題</h3>
    <p>${KAKO.rounds.map(R => "第" + R.r + "回").join("・")}の理学療法士国家試験、計${n}問（各回 午前100問・午後100問）。解説つきは${ex}問です。</p>
    <p>厚生労働省が公開している第41〜61回の問題を、順に追加しています。図は問題冊子・別冊から切り出しています。</p>
    <p>採点除外になった問題は「採点除外」と表示し、点数に入れません。複数の正答が認められた問題は、どれを選んでも正解になります。</p></section>
  <section class="card"><h3>出典</h3>
    <p>問題と正答は、厚生労働省ホームページで公開されている「理学療法士国家試験の問題および正答」を加工して作成しています（公共データ利用規約 第1.0版）。各回の出典は、回の画面のいちばん下に載せています。</p>
    <p>問題文はPDFから取り出したもので、表示の都合で改行や組合せの区切り（―）などの形を変えています。解説は独自に作成したもので、厚生労働省が作成したものではありません。</p>
    <p class="small"><a href="https://www.mhlw.go.jp/chosakuken/index.html" target="_blank" rel="noopener">厚生労働省ホームページの利用規約</a></p></section>
  <section class="card"><h3>記録</h3>
    <p>解いた記録はこの端末のブラウザにだけ保存されます（理学療法士国試アプリの記録とは別です）。</p>
    <button class="big sec" onclick="if(confirm('解いた記録をすべて消しますか？元に戻せません。')){S={ans:{},exams:[],cur:null,marks:{}};save();go('home')}">記録をすべて消す</button></section>`;
}

window.addEventListener("pagehide", save);
go("home");
