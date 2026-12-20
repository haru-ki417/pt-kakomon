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
// 第46回以前は出題の区分が今と違う（区分を確かめられていない）ので「旧形式」とし、1問1点で集計する
const kind = q => q.R.old ? "old" : q.n <= 20 ? "jit" : q.n <= 50 ? "pt" : "base";
const KIND = { jit: "実地問題", pt: "専門（理学療法）", base: "専門基礎", old: "第46回以前の形式" };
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

// ---------- 小さな部品 ----------
const FIRST = 41, LAST = 61;                       // 厚生労働省が公開している回（第41回 2006年〜第61回 2026年）
const yearOf = r => r + 1965;
const back = (onclick, text) => `<button class="back" onclick="${onclick}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>${text}</button>`;
// 赤ペンの ○（正解）と レ（まちがい）。描く動きは一度だけ
const PEN_O = `<svg class="pen o" viewBox="0 0 60 60" aria-hidden="true"><path pathLength="1" d="M34 6C50 6 57 18 55 32C53 46 40 54 26 53C12 52 4 41 6 27C8 15 19 6 38 9"/></svg>`;
const PEN_V = `<svg class="pen v" viewBox="0 0 60 60" aria-hidden="true"><path pathLength="1" d="M8 30C12 35 16 42 20 50C29 33 41 18 56 6"/></svg>`;
const fmtDate = s => { const d = new Date(s); return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`; };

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
function shelf() {
  const have = new Map(KAKO.rounds.map(R => [R.r, R]));
  let sp = "", nums = "";
  for (let r = FIRST; r <= LAST; r++) {
    const R = have.get(r);
    if (R) {
      const st = stats(R.qs);
      sp += `<button class="spine ${r === LAST ? "new" : ""}" onclick="openRound(${r})" aria-label="第${r}回（${st.done}/${st.all}問）"><i style="height:${Math.round(st.done / st.all * 100)}%"></i></button>`;
      nums += `<span>${r}</span>`;
    } else {
      sp += `<span class="spine soon" aria-label="第${r}回（準備中）"></span>`;
      nums += `<span class="soon">${r}</span>`;
    }
  }
  return `<section class="shelf"><div class="shelf-h"><b>第${FIRST}回〜第${LAST}回</b><span>収録 ${KAKO.rounds.length}回・準備中 ${LAST - FIRST + 1 - KAKO.rounds.length}回</span></div>
    <div class="spines">${sp}</div><div class="spine-n">${nums}</div>
    <div class="shelf-y"><span>${yearOf(FIRST)}年</span><span>${yearOf(LAST)}年</span></div>
    <div class="legend"><span><i class="f"></i>解いた分</span><span><i></i>収録済み</span><span><i class="s"></i>準備中</span></div></section>`;
}
function home() {
  const st = stats(ALL);
  const wrong = ALL.filter(q => S.ans[q.id] && S.ans[q.id].last < 0 && !q.ex);
  const marked = ALL.filter(q => S.marks[q.id]);
  const resume = S.cur && S.cur.mode === "exam" ? S.cur : null;
  const byKind = k => stats(ALL.filter(q => kind(q) === k));
  let h = `<div class="desk-h"><h2>本物の過去問を、<br>本番と同じ形で。</h2><p>厚生労働省が公開している問題と正答をそのまま使っています。</p></div>`;
  h += shelf();
  h += `<dl class="stats">
      <div><dt>解いた問題</dt><dd class="num">${st.done}<small>/${st.all}</small></dd></div>
      <div><dt>正答率</dt><dd class="num">${st.rate ?? "—"}<small>${st.rate == null ? "" : "%"}</small></dd></div>
      <div><dt>本番形式</dt><dd class="num">${S.exams.length}<small>回</small></dd></div>
    </dl>`;
  if (resume) h += `<section class="card"><div class="sec-h"><h2>本番形式の続き</h2></div>
    <p class="hint">第${resume.r}回 ${SES[resume.s]}。残り時間 ${fmtTime(resume.left)}</p>
    <button class="big" onclick="examResume()">続きから解く</button></section>`;
  h += `<section class="card"><div class="sec-h"><h2>解き直す</h2></div><div class="list">
    <button class="li" onclick="startSet('wrong')" ${wrong.length ? "" : "disabled"}><span>前回まちがえた問題<small>正解するとこの一覧から外れます</small></span><span class="li-n num">${wrong.length}</span></button>
    <button class="li" onclick="startSet('mark')" ${marked.length ? "" : "disabled"}><span>付箋をつけた問題<small>問題の右上の付箋でつけ外しできます</small></span><span class="li-n num">${marked.length}</span></button>
    <button class="li" onclick="startSet('new')"><span>まだ解いていない問題から20問<small>新しい回から順に出します</small></span></button>
    <button class="li" onclick="startSet('rand')"><span>全部の回からランダムに20問</span></button>
  </div></section>`;
  h += `<section class="card"><div class="sec-h"><h2>区分で解く</h2><span class="hint">各回の午前・午後</span></div><div class="list">` +
    ["jit", "pt", "base"].map(k => { const s = byKind(k); return `<button class="li" onclick="startSet('k:${k}')"><span>${KIND[k]}<small>${k === "jit" ? "1〜20問（1問3点）" : k === "pt" ? "21〜50問" : "51〜100問（作業療法士と共通）"}・正答率 ${s.rate ?? "—"}${s.rate == null ? "" : "%"}</small></span><span class="li-n num">${s.done}/${s.all}</span></button>`; }).join("") +
    `</div><p class="hint">ランダムに20問ずつ出します。</p></section>`;
  $("home").innerHTML = h;
}

// ---------- 回の一覧 ----------
function rounds() {
  const have = new Map(KAKO.rounds.map(R => [R.r, R]));
  let h = `<div class="sec-h"><h2>回ごと</h2><span class="hint">新しい回から</span></div>`;
  for (let r = LAST; r >= FIRST; r--) {
    const R = have.get(r);
    if (!R) {
      h += `<div class="cover-row soon"><span class="booklet"><small>第</small><b>${r}</b></span><span class="cover-body"><span class="cover-t"><b>第${r}回</b><span>${yearOf(r)}年</span></span>準備中（1字ずつ確かめて追加します）</span></div>`;
      continue;
    }
    const sess = s => { const st = stats(R.qs.filter(q => q.s === s)); return `<span class="sessbar"><span>${SES[s]}</span><u><i style="width:${st.done}%"></i></u><span class="num">${st.done}<small>/100</small></span></span>`; };
    const ex = S.exams.filter(e => e.r === r);
    h += `<button class="cover-row trow" onclick="openRound(${r})"><span class="booklet"><small>第</small><b>${r}</b></span>
      <span class="cover-body"><span class="cover-t"><b>第${r}回</b><span>${fmtDate(R.date)}${ex.length ? `・本番形式 ${ex.length}回` : ""}</span></span>${sess("am")}${sess("pm")}</span></button>`;
  }
  $("rounds").innerHTML = h;
}

// ---------- 回の画面：表紙と解答用紙 ----------
const BANDS = [["jit", 1, 20, "実地問題", "1問3点"], ["pt", 21, 50, "専門（理学療法）", "1問1点"], ["base", 51, 100, "専門基礎", "作業療法士と共通"]];
const BANDS_OLD = [["old", 1, 100, "問題", "この回は1問1点で集計します"]];
function openRound(r) {
  const R = KAKO.rounds.find(x => x.r === r);
  const P = R.pass;
  let h = back("go('rounds')", "回の一覧") + `<section class="cover">
      <p class="cover-sub">理学療法士国家試験</p>
      <p class="cover-no">第<b>${R.r}</b>回</p>
      <p class="cover-date">${fmtDate(R.date)} 実施（${yearOf(R.r)}年）</p>
      ${P ? `<dl class="passbox"><div><dt>合格基準：総得点</dt><dd><span class="num">${P.t}</span><small>点以上 / ${P.tm}点</small></dd></div><div><dt>合格基準：実地問題</dt><dd><span class="num">${P.j}</span><small>点以上 / ${P.jm}点</small></dd></div></dl>
      <p class="passcap">午前と午後を合わせた点数で、両方を満たすと合格です。</p>`
        : `<p class="passcap">この回の合格基準は、厚生労働省の発表を確かめられていません。目安は総得点の約6割です。</p>`}
    </section>${R.note ? `<p class="note">${esc(R.note)}</p>` : ""}`;
  ["am", "pm"].forEach(s => {
    const qs = R.qs.filter(q => q.s === s);
    const st = stats(qs);
    const ex = S.exams.filter(e => e.r === r && e.s === s);
    const last = ex[ex.length - 1];
    h += `<section class="answersheet"><div class="as-h"><h2>${SES[s]}<small>解答用紙</small></h2><span class="num">${st.done}<small>/100</small></span></div>
      ${last ? `<p class="lastexam">前回の本番形式 <b>${last.score}</b>/${last.max}点（${Math.round(last.score / last.max * 100)}%）</p>` : ""}` +
      (R.old ? BANDS_OLD : BANDS).map(([k, a, b, name, note]) => `<div class="band">${name}<span>${a}〜${b}問・${note}</span></div><div class="qgrid">` +
        qs.filter(q => q.n >= a && q.n <= b).map(q => { const x = S.ans[q.id]; return `<button class="qg ${q.ex ? "ex" : x ? (x.last > 0 ? "ok" : "ng") : ""}" onclick="startRound(${r},'${s}',${q.n})" aria-label="${q.n}問${q.ex ? "（採点除外）" : x ? (x.last > 0 ? "（正解）" : "（不正解）") : ""}">${q.n}</button>`; }).join("") + `</div>`).join("") +
      `<p class="sheet-key"><span><em>○</em> 前回正解</span><span><em>レ</em> 前回まちがい</span><span>斜線 採点除外</span><span>番号を押すとその問題から</span></p>
      <div class="row as-actions"><button class="big" onclick="examStart(${r},'${s}')">本番形式で解く</button><button class="big sec" onclick="startRound(${r},'${s}')">1問ずつ練習</button></div>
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
  // スキャンの回の別冊：別冊全体をめくって見る（各ページの図の上に No. が印刷されている）
  const book = q.book ? `<button class="bookbtn" onclick='zoom(${JSON.stringify(q.book)})'><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h6a2 2 0 0 1 2 2v12a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v12a2 2 0 0 1 2-2h6z"/></svg><span>別冊を見る<small>${q.book.length}ページ。問題の No. の図をさがしてください</small></span></button>` : "";
  if (!list.length) return book;
  return book + `<div class="figs">${list.map(f => { const b = /b\d/.test(f.split("/").pop()); return `<button class="figbtn ${b ? "b" : ""}" onclick="zoom('${f}')" aria-label="図を拡大"><img src="${f}" loading="lazy" alt="問題の図${b ? "（別冊）" : ""}"></button>`; }).join("")}</div>`;
}
function qHead(q, noMark) {
  const tags = [KIND[kind(q)], q.two ? "2つ選ぶ" : "", q.ex ? "採点除外" : ""].filter(Boolean);
  return `<div class="qhead"><span class="qno">${q.n}</span><span class="qmeta"><b>第${q.r}回 ${SES[q.s]}</b>${tags.map(t => `<span class="tag ${t === "採点除外" ? "" : "g"}">${t}</span>`).join("")}</span></div>` +
    (noMark ? "" : `<button class="mark ${S.marks[q.id] ? "on" : ""}" onclick="toggleMark('${q.id}')" aria-pressed="${!!S.marks[q.id]}">付箋</button>`);
}
// 選択肢が番号だけ（図や画像の中に選択肢がある）なら、番号を横一列に並べる
const numOnly = q => q.c.every((c, i) => c === String(i + 1));
function qImgs(q) {
  return `<div class="figs qimgs">${q.img.map(f => `<button class="figbtn qimg" onclick="zoom('${f}')" aria-label="問題を拡大"><img src="${f}" loading="lazy" alt="問題文（問題冊子の画像）"></button>`).join("")}</div>`;
}
function qBody(q) {
  let h = "";
  if (q.case) h += `<div class="case"><p class="case-h">次の文により、${q.cs.join("、")}の問いに答えよ。</p><p>${esc(q.case).replace(/\n/g, "<br>")}</p></div>`;
  // 文字を取り出せないスキャン画像の回は、問題冊子の画像をそのまま見せる（読み取りの誤りを入れないため）
  // 症例文の画像 → 問題の画像 → 別冊 の順
  if (q.img) h += `<p class="small imgnote">この回は問題冊子の画像で表示しています。番号を選んで答えてください。</p>` + (q.cfig ? qImgs({ img: q.cfig }) : "") + qImgs(q) + figs({ ...q, cfig: null });
  else h += `<p class="qtext">${esc(q.q).replace(/\n/g, "<br>")}</p>` + figs(q);
  return h;
}
function showQ() {
  const q = BYID[Q.list[Q.i]];
  Q.picks = []; Q.done = false;
  let h = `<div class="qtop">${back("Q.back()", "終わる")}<div class="bar"><i style="width:${(Q.i) / Q.list.length * 100}%"></i></div><span class="small num">${Q.i + 1} / ${Q.list.length}</span></div>`;
  h += `<article class="page">${qHead(q) + qBody(q)}</article>`;
  h += `<div id="chs" class="${numOnly(q) ? "nums" : ""}">${q.c.map((c, i) => `<button class="choice" data-i="${i + 1}" onclick="pick(${i + 1})"><span class="no">${i + 1}</span><span>${esc(c)}</span></button>`).join("")}</div>`;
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
    if (Q.picks.includes(i)) b.classList.add("picked");
    if (q.ex) return;
    if (okSet.has(i)) { b.classList.add("ok"); b.querySelector(".no").insertAdjacentHTML("beforeend", PEN_O); }
    else if (Q.picks.includes(i)) { b.classList.add("ng"); b.querySelector(".no").insertAdjacentHTML("beforeend", PEN_V); }
  });
  if ($("judge")) $("judge").remove();
  const ex = KAKO.exp[q.id];
  $("after").innerHTML = `<div class="exp ${ok === null ? "ex" : ok ? "ok" : "ng"}">${ok === null ? "" : ok ? PEN_O : PEN_V}<b class="v">${ok === null ? "採点除外の問題" : ok ? "正解" : "不正解"}</b>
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
  document.querySelectorAll(".mark").forEach(b => { b.classList.toggle("on", !!S.marks[id]); b.setAttribute("aria-pressed", !!S.marks[id]); });
}

// ---------- 本番形式（100問・160分） ----------
let TIMER = null;
const fmtTime = sec => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;
async function examStart(r, s) {
  if (S.cur && S.cur.mode === "exam" && !(await ask("途中の本番形式があります。新しく始めると途中の分は消えます。始めますか？", "新しく始める"))) return;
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
  let h = `<div class="mhead"><span class="mt"><b>第${C.r}回 ${SES[C.s]}</b><span class="small">${done}/100 解答</span><span class="bar"><i style="width:${done}%"></i></span></span><span class="clock"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M10 3h4"/></svg><span id="mtime" class="mtime num">${fmtTime(C.left)}</span></span></div>`;
  if (showPal) h += `<div class="pal" aria-label="解答用紙">${qs.map((x, i) => `<button class="${(C.picks[x.n] || []).length ? "done" : ""} ${i === C.idx ? "cur" : ""}" onclick="S.cur.idx=${i};examRender()">${x.n}</button>`).join("")}</div>`;
  h += `<article class="page">${qHead(q, true) + qBody(q)}</article>`;
  h += `<div id="chs" class="${numOnly(q) ? "nums" : ""}">${q.c.map((c, i) => `<button class="choice ${picks.includes(i + 1) ? "sel" : ""}" onclick="examPick(${i + 1})"><span class="no">${i + 1}</span><span>${esc(c)}</span></button>`).join("")}</div>`;
  h += `<div class="row examnav"><button class="big sec" onclick="examMove(-1)" ${C.idx === 0 ? "disabled" : ""}>前へ</button><button class="big sec" onclick="examRender(${!showPal})">${showPal ? "用紙を閉じる" : "解答用紙"}</button><button class="big sec" onclick="examMove(1)" ${C.idx === 99 ? "disabled" : ""}>次へ</button></div>`;
  h += `<button class="big finish" onclick="examFinish()">解答を終えて採点する</button><button class="link" onclick="examQuit()">中断してホームへ（続きは後で）</button>`;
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
async function examFinish(timeUp, force) {
  const C = S.cur, qs = examQs();
  const blank = qs.filter(q => !(C.picks[q.n] || []).length).length;
  if (!timeUp && !force && blank && !(await ask(`まだ答えていない問題が ${blank}問 あります。採点しますか？`, "採点する", "続ける"))) return;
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
  // 合格基準は午前・午後の合計で決まるので、1回分はその回の基準の割合を目安にする
  const P = KAKO.rounds.find(x => x.r === C.r).pass;
  const tr = P ? P.t / P.tm : 0.6, jr = P ? P.j / P.jm : 0.35;
  const okT = score >= max * tr, okJ = !jm || j >= jm * jr;
  const gauge = (name, v, m, ratio) => `<div class="gauge"><div class="gauge-h"><span>${name}</span><span><b>${v}</b> / ${m}点</span></div>
    <div class="gauge-t"><i style="width:${v / m * 100}%"></i><s style="left:calc(${ratio * 100}% - 1px)"></s></div>
    <div class="gauge-c"><span style="left:${ratio * 100}%" data-l="合格の目安 ${Math.ceil(m * ratio)}点"></span></div></div>`;
  let h = `<section class="result"><h2>第${C.r}回 ${SES[C.s]}の結果</h2>
    <p class="score">${score}<small>/${max}点</small></p>
    <p class="hint">得点率 ${rate}%${timeUp ? "・時間切れで採点しました" : ""}</p>
    ${gauge("総得点", score, max, tr)}${jm ? gauge("実地問題（1〜20問）", j, jm, jr) : ""}
    <p class="verdict">${okT && okJ ? PEN_O + "<span>合格基準の割合を、この1回分で超えています。</span>" : PEN_V + `<span>${!okT ? "総得点" : "実地問題"}が合格基準の割合に届いていません。</span>`}</p>
    <p class="small">合格基準は午前・午後を合わせた点数で決まります。ここでは${P ? `第${C.r}回の基準（総得点 ${P.t}/${P.tm}点・実地 ${P.j}/${P.jm}点）` : (jm ? "総得点6割・実地3割5分" : "総得点6割（この回は合格基準を確かめられていないため）")}と同じ割合を目安にしています。</p>
    <button class="big" onclick="openRound(${C.r})">回の画面へ</button></section>
    <div class="sec-h"><h2>答え合わせ</h2><span class="hint">まちがえた問題から</span></div>`;
  res.sort((a, b) => (a.ok === false ? 0 : 1) - (b.ok === false ? 0 : 1) || a.q.n - b.q.n);
  h += res.map(({ q, p, ok }) => `<details class="rev ${ok === false ? "ng" : "ok"}"><summary>${q.n}問 <span class="rv">${ok === null ? "採点除外" : ok ? "正解" : "不正解"}</span><span class="small">（あなたの解答：${p.length ? p.join("・") : "なし"}／正答：${esc(answerText(q))}）</span></summary>
    ${qBody(q)}<ol class="revc">${q.c.map((c, i) => `<li class="${q.a.flat().includes(i + 1) ? "okc" : p.includes(i + 1) ? "ngc" : ""}">${esc(c)}</li>`).join("")}</ol>
    ${KAKO.exp[q.id] ? `<div class="kaisetsu">${KAKO.exp[q.id]}</div>` : ""}</details>`).join("");
  $("exam").innerHTML = h;
  document.body.classList.remove("exam");
  JPW.wrap($("exam"));
  window.scrollTo(0, 0);
}

// ---------- 確認の小窓（confirm の代わり。ホーム画面のアプリやプレビューでも同じように動く） ----------
function ask(msg, yes = "はい", no = "やめる") {
  return new Promise(res => {
    const d = document.createElement("div");
    d.className = "ask"; d.setAttribute("role", "dialog");
    d.innerHTML = `<div class="ask-box"><p>${esc(msg)}</p><div class="row"><button class="big sec" data-v="0">${esc(no)}</button><button class="big" data-v="1">${esc(yes)}</button></div></div>`;
    d.onclick = e => { const b = e.target.closest("button"); if (!b) return; d.remove(); res(b.dataset.v === "1"); };
    document.body.appendChild(d); d.querySelector('[data-v="1"]').focus();
  });
}

// ---------- 図の拡大 ----------
// 拡大表示：下のボタン（−・＋・元の大きさ・閉じる）と、2本指の拡大・縮小、ダブルタップで操作する。
// ページ全体は拡大させない（拡大したまま戻せなくなるため）。戻るジェスチャー・Escキーでも閉じる
let ZS = 1;
function zset(s, cx, cy) {
  const box = $("zoom").querySelector(".zbox");
  const old = ZS; ZS = Math.min(4, Math.max(1, s));
  const rx = (box.scrollLeft + (cx ?? box.clientWidth / 2)) / box.scrollWidth;
  const ry = (box.scrollTop + (cy ?? box.clientHeight / 2)) / box.scrollHeight;
  box.style.setProperty("--zs", ZS);
  if (old !== ZS) { box.scrollLeft = rx * box.scrollWidth - (cx ?? box.clientWidth / 2); box.scrollTop = ry * box.scrollHeight - (cy ?? box.clientHeight / 2); }
  $("zoom").querySelector(".zpct").textContent = Math.round(ZS * 100) + "%";
}
function zoom(src) {
  const z = $("zoom"), box = z.querySelector(".zbox");
  const list = Array.isArray(src) ? src : [src];
  box.innerHTML = list.map(s => `<img src="${s}" alt="">`).join("");
  box.classList.toggle("many", list.length > 1);
  z.classList.remove("hide"); document.body.classList.add("zooming");
  box.scrollTop = 0; box.scrollLeft = 0; zset(1);
  try { history.pushState({ zoom: 1 }, ""); } catch (e) { }
}
function zhide() { $("zoom").classList.add("hide"); document.body.classList.remove("zooming"); }
function zclose() { if (history.state && history.state.zoom) history.back(); else zhide(); }
window.addEventListener("popstate", () => { if (!$("zoom").classList.contains("hide")) zhide(); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && !$("zoom").classList.contains("hide")) zclose(); });
$("zoom").addEventListener("click", e => {
  const b = e.target.closest("[data-z]");
  if (!b) { if (e.target === $("zoom").querySelector(".zbox")) zclose(); return; }   // 画像のまわりを押しても閉じる
  const k = b.dataset.z;
  if (k === "close") zclose(); else if (k === "in") zset(ZS * 1.5); else if (k === "out") zset(ZS / 1.5); else zset(1);
});
(() => {
  const box = $("zoom").querySelector(".zbox");
  let d0 = 0, s0 = 1, lastTap = 0;
  const dist = t => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
  box.addEventListener("touchstart", e => {
    if (e.touches.length === 2) { d0 = dist(e.touches); s0 = ZS; }
    else if (e.touches.length === 1) {
      const now = Date.now();
      if (now - lastTap < 300) { const r = box.getBoundingClientRect(); zset(ZS > 1.2 ? 1 : 2.5, e.touches[0].clientX - r.left, e.touches[0].clientY - r.top); e.preventDefault(); }
      lastTap = now;
    }
  }, { passive: false });
  box.addEventListener("touchmove", e => {
    if (e.touches.length === 2 && d0) {
      e.preventDefault();
      const r = box.getBoundingClientRect();
      zset(s0 * dist(e.touches) / d0, (e.touches[0].clientX + e.touches[1].clientX) / 2 - r.left, (e.touches[0].clientY + e.touches[1].clientY) / 2 - r.top);
    }
  }, { passive: false });
  box.addEventListener("touchend", e => { if (e.touches.length < 2) d0 = 0; });
  // iPhone の Safari はページ全体の拡大の合図（gesture）を出すので止める
  ["gesturestart", "gesturechange"].forEach(t => box.addEventListener(t, e => e.preventDefault(), { passive: false }));
})();

// ---------- 情報 ----------
function about() {
  const n = ALL.length, ex = Object.keys(KAKO.exp).length;
  $("about").innerHTML = `<div class="sec-h"><h2>このアプリについて</h2></div>
  <section class="card"><h3>収録している問題</h3>
    <p>${KAKO.rounds.map(R => "第" + R.r + "回").join("・")}の理学療法士国家試験、計${n}問（各回 午前100問・午後100問）。解説つきは${ex}問です。</p>
    <p>図は問題冊子・別冊から切り出しています。第41〜46回と第53回は、厚生労働省のPDFが文字のないスキャン画像なので、読み取りの誤りが入らないよう問題冊子の画像をそのまま表示しています。</p>
    <p>第46回以前は今と出題の区分（実地問題など）が違い、区分と合格基準を確かめられていないため、1問1点で集計しています。</p>
    <p>採点除外になった問題は「採点除外」と表示し、点数に入れません。複数の正答が認められた問題は、どれを選んでも正解になります。</p></section>
  <section class="card"><h3>出典</h3>
    <p>問題と正答は、厚生労働省ホームページで公開されている「理学療法士国家試験の問題および正答」を加工して作成しています（公共データ利用規約 第1.0版）。各回の出典は、回の画面のいちばん下に載せています。</p>
    <p>問題文はPDFから取り出したもので、表示の都合で改行や組合せの区切り（―）などの形を変えています。分数の式など、1行に直したものもあります。解説は独自に作成したもので、厚生労働省が作成したものではありません。</p>
    <p class="small"><a href="https://www.mhlw.go.jp/chosakuken/index.html" target="_blank" rel="noopener">厚生労働省ホームページの利用規約</a></p></section>
  <section class="card"><h3>記録</h3>
    <p>解いた記録はこの端末のブラウザにだけ保存されます（理学療法士国試アプリの記録とは別です）。</p>
    <button class="big sec" onclick="ask('解いた記録をすべて消しますか？元に戻せません。','消す').then(y=>{if(y){S={ans:{},exams:[],cur:null,marks:{}};save();go('home')}})">記録をすべて消す</button></section>`;
}

window.addEventListener("pagehide", save);
go("home");
