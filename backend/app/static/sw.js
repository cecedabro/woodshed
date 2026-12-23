/** Service worker for the PWA (SPEC 10.3, docs/frontend.md §pwa).

Only /static/ requests are handled: network first, so a new release is picked up at once, with the
cached copy as the fallback when offline. URLs with ?v=<hash> never change, so the browser's own
cache answers those without asking the server. Everything else goes to the network untouched.
*/

var CACHE_NAME = "woodshed-static-v1";

self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", function (event) {
  if (event.request.method !== "GET") return;

  var url = new URL(event.request.url);
  if (url.origin !== self.location.origin || !url.pathname.startsWith("/static/")) return;

  event.respondWith(
    fetch(event.request)
      .then(function (response) {
        if (response.status === 200) {
          var clone = response.clone();
          caches.open(CACHE_NAME).then(function (cache) {
            cache.put(event.request, clone);
          });
        }
        return response;
      })
      .catch(function () {
        return caches.match(event.request).then(function (cached) {
          return cached || Response.error();
        });
      })
  );
});
