const cacheName = 'freshlens-shell-v8';
const assets = ['/fresh/offline.html', '/fresh/style.css', '/fresh/ui.js', '/fresh/views.js', '/fresh/copy.js', '/fresh/offline.js',
  '/fresh/logo.png', '/fresh/market-produce.webp', '/fresh/manrope-latin.woff2',
  '/fresh/icon.png', '/fresh/icon-192.png', '/fresh/icon-512.png', '/manifest.webmanifest'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll(assets)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('freshlens-shell-') &&
    key !== cacheName).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return;
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request).catch(() => caches.match('/fresh/offline.html')));
  } else if (assets.includes(url.pathname)) {
    event.respondWith(fetch(event.request).catch(() => caches.match(url.pathname)));
  }
});
