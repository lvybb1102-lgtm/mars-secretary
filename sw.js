/* 마르스 비서실 — 오프라인 백업용 서비스 워커 (네트워크 우선, 실패 시 캐시)
   v8: 통합 지침서 v2(knowledge_base.json) 자동 탑재 · 무료 AI(Groq/OpenRouter) · 캐시 갱신
   v9: 작업실 상단 📚 교육·통합 지침서 보기 카드 추가 · 캐시 갱신
   knowledge_base.json은 항상 네트워크 우선(no-store)으로 받아 새벽 02:00 교육 추가분이 바로 반영되게 한다. */
const CACHE = 'mars-secretary-v9';
const ASSETS = ['./', './index.html', './manifest.webmanifest', './knowledge_base.json', './icon-192.png', './icon-512.png', './assets/office-map.jpg'];

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).catch(() => {}));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  const path = new URL(req.url).pathname;
  /* 지식 베이스: 네트워크 우선 + 캐시 금지 요청, 오프라인일 때만 캐시본 */
  if (/\/knowledge_base\.json$/i.test(path)) {
    e.respondWith(
      fetch(req.url, { cache: 'no-store' })
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
          }
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit || new Response('{}', { status: 503, headers: { 'Content-Type': 'application/json' } })))
    );
    return;
  }
  e.respondWith(
    fetch(req)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      })
      .catch(() => caches.match(req).then((hit) => hit || caches.match('./index.html')))
  );
});
