/** Service worker for the PWA (SPEC 10.3, docs/frontend.md §pwa).

Caches only /static/ assets with a cache-first strategy. Everything else
passes through to the network — this SW never calls respondWith for
non-static requests so normal navigation and API calls are untouched.
*/

var CACHE_NAME = "woodshed-static-v1";

self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("fetch", function (event) {
  if (event.request.method !== "GET") return;

  var url = new URL(event.request.url);
  if (!url.pathname.startsWith("/static/")) return;

  event.respondWith(
    caches.match(event.request).then(function (cached) {
      if (cached) return cached;
      return fetch(event.request).then(function (response) {
        if (response.status !== 200) return response;
        var clone = response.clone();
        caches.open(CACHE_NAME).then(function (cache) {
          cache.put(event.request, clone);
        });
        return response;
      });
    })
  );
});
