// オフラインで使うためのサービスワーカー
// 問題データと画面はまとめて保存。図は一度表示したものから保存していく
// データを更新したら CACHE の番号を上げる
const CACHE = "ptkakomon-v2";
const FILES = [
  "./", "./index.html", "./manifest.webmanifest", "./css/base.css", "./css/app.css",
  "./fonts/barlow-condensed-600.woff2", "./fonts/barlow-condensed-700.woff2",
  "./js/kako.js", "./js/jpwrap.js", "./js/app.js",
  "./data/r61.js", "./data/r60.js", "./data/r59.js", "./data/r58.js", "./data/r50.js", "./data/r49.js",
  "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png"
];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(caches.open(CACHE).then(c => c.match(e.request, { ignoreSearch: true }).then(hit => {
    const net = fetch(e.request).then(res => { if (res.ok) c.put(e.request, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  })));
});
