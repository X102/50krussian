// Service worker: cho phép cài app và tra từ khi không có mạng.
// Khi cập nhật dữ liệu: tăng CACHE (và DATA_VERSION trong index.html).
const CACHE = '50k-ru-v3';
const SHELL = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png',
  './vendor/bootstrap.min.css',
  './vendor/bootstrap.bundle.min.js'
];

self.addEventListener('install', (e) => {
  // Lưu từng tệp riêng lẻ: một tệp lỗi không làm hỏng cả bước cài
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => Promise.all(SHELL.map((u) => c.add(u).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('50k-ru-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function isPage(req) {
  if (req.mode === 'navigate') return true;
  const u = new URL(req.url);
  return u.origin === location.origin && (u.pathname.endsWith('/') || u.pathname.endsWith('index.html'));
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  const sameOrigin = u.origin === location.origin;
  if (!sameOrigin) return; // dịch máy, link ngoài: đi thẳng ra mạng

  if (isPage(req)) {
    // Trang chính: ưu tiên mạng để luôn có bản mới, mất mạng thì dùng bản đã lưu
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put('./index.html', copy));
          return res;
        })
        .catch(() => caches.match('./index.html', { ignoreSearch: true }))
    );
    return;
  }

  // Dữ liệu, icon, Bootstrap: lấy từ bộ nhớ trước, chưa có thì tải và lưu lại
  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      });
    })
  );
});
