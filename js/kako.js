// 過去問データの入れ物。data/r**.js が KAKO.add(...) で回ごとに登録する。解説は data/e**.js が KAKO.explain(...) で登録する
"use strict";
const KAKO = {
  rounds: [],
  exp: {},
  add(r) { this.rounds.push(r); this.rounds.sort((a, b) => b.r - a.r); },
  explain(map) { Object.assign(this.exp, map); }
};
