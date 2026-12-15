/* KendeSafe - Service worker (application installable)
   Réseau d'abord : on prend toujours la version la plus récente des fichiers.
   Le cache ne sert que si le téléphone n'a pas de connexion. */
var CACHE = "kendesafe-v4";

self.addEventListener("install", function () { self.skipWaiting(); });

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (noms) {
    return Promise.all(noms.filter(function (n) { return n !== CACHE; }).map(function (n) { return caches.delete(n); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (e) {
  if (e.request.method !== "GET" || new URL(e.request.url).pathname.indexOf("/static/") !== 0) { return; }
  e.respondWith(fetch(e.request).then(function (r) {
    var copie = r.clone();
    caches.open(CACHE).then(function (c) { c.put(e.request, copie); });
    return r;
  }).catch(function () { return caches.match(e.request); }));
});
