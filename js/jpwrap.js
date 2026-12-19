// 日本語の改行を、ことばの途中ではなく「まとまり」の切れ目で起こすための小さな道具
// 例：「肩峰を通る床への垂直線」→「肩峰を｜通る｜床への｜垂直線」。まとまりの中では改行しない（white-space:nowrap）
// ・ひらがな（助詞・送りがな）と閉じかっこ・句読点・「・」は前のまとまりにつける
// ・開きかっこは次のまとまりにつける
// ・カタカナと漢字の境目は、4文字以上続いたときだけ切れ目にする（パラシュート｜反応）
// ・漢字1文字だけのまとまりは前につなげる（結ぶ線）
// ・とても長いまとまり（16文字超）は、ふつうの改行にまかせる
// 画面の幅に入らないまとまりは、あとから fit() で nowrap を外す（文字切れを起こさない）
"use strict";
const JPW = (() => {
  const H = /[ぁ-ゟ]/, OPEN = /[（「『【〈《(［\[]/, CLOSE = /[）」』】〉》)］\]、。，．,.・：:；;！？!?％%°→]/;
  const KATA = /[゠-ヿｰ]/, CJK = /[぀-ヿ㐀-鿿]/, SP = /\s/;
  const MAX = 16;
  function phrases(text) {
    const out = []; let cur = "", st = 0, run = 0, prevK = null;   // st 0:頭 1:内容 2:ひらがなの尾 3:閉じ
    const push = () => { if (cur) out.push(cur); cur = ""; run = 0; prevK = null; };
    const chars = [...text];
    chars.forEach((ch, i) => {
      // 「3か月」「2か所」の「か」は数の一部として扱う
      if ((ch === "か" || ch === "ヶ") && /[月所国]/.test(chars[i + 1] || "") && /[0-9０-９〜]/.test(chars[i - 1] || "")) { cur += ch; return; }
      if (SP.test(ch)) { push(); out.push(ch); st = 0; return; }
      if (OPEN.test(ch)) { if (st > 0) push(); cur += ch; st = 0; return; }
      if (CLOSE.test(ch)) { cur += ch; st = 3; return; }
      if (H.test(ch)) { cur += ch; st = 2; return; }
      const k = KATA.test(ch);
      if (st >= 2 || (st === 1 && prevK !== null && k !== prevK && run >= 4)) { push(); }
      cur += ch; st = 1; run++; prevK = k;
    });
    push();
    // 「結ぶ｜線」のように、漢字1文字だけが行頭に残るまとまりは前につなげる
    for (let i = out.length - 1; i > 0; i--) {
      const core = out[i].replace(new RegExp(CLOSE.source, "g"), "");
      if ([...core].length === 1 && /[\u3400-\u9fff]/.test(core) && !SP.test(out[i - 1]) && !OPEN.test(out[i][0])) { out[i - 1] += out[i]; out.splice(i, 1); }
    }
    return out;
  }
  function wrapNode(node) {
    const t = node.nodeValue;
    if (!t || t.length < 4 || !CJK.test(t)) return;
    const f = document.createDocumentFragment();
    phrases(t).forEach(p => {
      if (p.length > 1 && [...p].length <= MAX && CJK.test(p)) {
        const s = document.createElement("span"); s.className = "jp"; s.textContent = p; f.appendChild(s);
      } else f.appendChild(document.createTextNode(p));
    });
    node.parentNode.replaceChild(f, node);
  }
  // root の中の文字をまとまりに分ける
  function wrap(root) {
    if (!root) return;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: n => n.parentNode.closest("script,style,svg,.jp,.nojp") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
    });
    const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
    nodes.forEach(wrapNode);
    fit(root);
  }
  // 欄の幅に入らないまとまりは、nowrap を外して欄の中で折り返させる
  function fit(root) {
    if (!root) return;
    root.querySelectorAll(".jp.loose").forEach(s => s.classList.remove("loose"));
    root.querySelectorAll(".jp").forEach(s => {
      const box = s.parentElement.closest("td,th,li,p,h1,h2,h3,h4,div,label,span:not(.jp):not(.ans)") || s.parentElement;
      const cs = getComputedStyle(box), inner = box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      if (inner > 0 && s.offsetWidth > inner + 0.5) s.classList.add("loose");
    });
  }
  return { phrases, wrap, fit };
})();
