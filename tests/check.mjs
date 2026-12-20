// 問題データの検査：node tests/check.mjs
import { readFileSync, existsSync, readdirSync } from "node:fs";
import vm from "node:vm";
const root = new URL("..", import.meta.url).pathname;
const html = readFileSync(root + "index.html", "utf8");
const scripts = [...html.matchAll(/<script src="([^"]+)"><\/script>/g)].map(m => m[1]).filter(s => s.startsWith("data/") || s === "js/kako.js");
const ctx = vm.createContext({});
vm.runInContext(scripts.map(s => readFileSync(root + s, "utf8")).join("\n") + ";globalThis.K=KAKO", ctx);
const K = ctx.K;
let ng = 0;
const fail = m => { ng++; console.log("NG", m); };
const ids = new Set();
for (const R of K.rounds) {
  if (R.qs.length !== 200) fail(`第${R.r}回: 問題数 ${R.qs.length}`);
  for (const s of ["am", "pm"]) {
    const ns = R.qs.filter(q => q.s === s).map(q => q.n).join(",");
    if (ns !== Array.from({ length: 100 }, (_, i) => i + 1).join(",")) fail(`第${R.r}回 ${s}: 問題番号が1〜100になっていない`);
  }
  for (const q of R.qs) {
    if (ids.has(q.id)) fail(`${q.id}: id が重複`); ids.add(q.id);
    if (q.img) { if (!q.img.length) fail(`${q.id}: 問題の画像がない`); }   // スキャンの回は問題文を画像で表示
    else if (!q.q || q.q.length < 6) fail(`${q.id}: 問題文が短い`);
    if (q.c.length !== 5) fail(`${q.id}: 選択肢が ${q.c.length} 個`);
    if (q.c.some(c => !c || /[\x00-\x08\x0b-\x1f〓]/.test(c))) fail(`${q.id}: 選択肢に空・制御文字・未登録の外字`);
    if (/[\x00-\x08\x0b-\x1f〓]/.test(q.q + (q.case || ""))) fail(`${q.id}: 問題文に制御文字・未登録の外字`);
    if (!q.ex && !q.a.length) fail(`${q.id}: 正答がない`);
    for (const set of q.a) {
      if (set.some(x => x < 1 || x > 5)) fail(`${q.id}: 正答が1〜5の外`);
      if (set.length !== (q.two ? 2 : 1)) fail(`${q.id}: 正答の数が問い（${q.two ? "2つ" : "1つ"}選ぶ）と合わない`);
    }
    for (const f of [...(q.img || []), ...(q.fig || []), ...(q.bfig || []), ...(q.cfig || []), ...(q.book || [])]) if (!existsSync(root + f)) fail(`${q.id}: 図 ${f} がない`);
    if (q.cs && !q.case && !q.cfig) fail(`${q.id}: 症例の問題なのに症例文がない`);
  }
  if (R.pass && (R.pass.t > R.pass.tm || R.pass.j > R.pass.jm)) fail(`第${R.r}回: 合格基準がおかしい`);
  if (!/^https:\/\/www\.mhlw\.go\.jp\//.test(R.src)) fail(`第${R.r}回: 出典URLがない`);
}
// 使っていない画像がないか
const used = new Set(K.rounds.flatMap(R => R.qs.flatMap(q => [...(q.img || []), ...(q.book || []), ...(q.fig || []), ...(q.bfig || []), ...(q.cfig || [])])));
for (const d of readdirSync(root + "img")) for (const f of readdirSync(root + "img/" + d)) if (!used.has(`img/${d}/${f}`)) fail(`img/${d}/${f}: どの問題からも使われていない`);
// サービスワーカーに全データが入っているか
const sw = readFileSync(root + "sw.js", "utf8");
for (const s of scripts) if (!sw.includes("./" + s)) fail(`sw.js に ${s} がない`);
console.log(`${K.rounds.length}回分 ${ids.size}問、図 ${used.size}枚を確認。${ng ? ng + "件の問題" : "すべて OK"}`);
process.exit(ng ? 1 : 0);
