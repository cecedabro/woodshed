/** Service worker for the PWA (SPEC 10.3, 12.8, docs/frontend.md §pwa).

- Pages: nav.js names the page behind a link as soon as it is touched. It is fetched right away and
  handed to the page switch a moment later. It lives in memory for a few seconds, is used once, and
  is thrown away when anything is saved. Pages are never stored.
- /static/ without a version: network first, so a new release is picked up at once, with the cached
  copy as the fallback when offline.
- /static/ with ?v=<hash>: left alone. These never change and the browser keeps them itself;
  passing them through here only delays the first frame of every page.
*/

var CACHE_NAME = "woodshed-static-v1";
var MAX_AGE = 5000; // ms a page fetched ahead may wait for its page switch
var QUIET = 1000; // ms after a save in which nothing is fetched ahead: it could be out of date

var ahead = new Map(); // url -> { at, response: Promise<Response | null> }
var savedAt = 0;

self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("message", function (event) {
  var url = event.data && event.data.ahead;
  if (!url || new URL(url).origin !== self.location.origin) return;
  if (Date.now() - savedAt < QUIET) return;
  var response = fetch(url, { credentials: "same-origin" }).then(
    function (r) {
      return r.ok && !r.redirected ? r : null; // a login redirect must happen for real
    },
    function () {
      return null;
    }
  );
  ahead.clear(); // only the last touched link matters
  ahead.set(url, { at: Date.now(), response: response });
  event.waitUntil(response);
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") {
    ahead.clear();
    savedAt = Date.now();
    return;
  }

  if (request.mode === "navigate") {
    var page = ahead.get(request.url);
    ahead.clear();
    if (!page || Date.now() - page.at > MAX_AGE || request.cache === "reload") return;
    event.respondWith(
      page.response.then(function (r) {
        return r || fetch(request);
      })
    );
    return;
  }

  var url = new URL(request.url);
  if (url.origin !== self.location.origin || !url.pathname.startsWith("/static/")) return;
  if (url.searchParams.has("v")) return;

  event.respondWith(
    fetch(request)
      .then(function (response) {
        if (response.status === 200) {
          var clone = response.clone();
          caches.open(CACHE_NAME).then(function (cache) {
            cache.put(request, clone);
          });
        }
        return response;
      })
      .catch(function () {
        return caches.match(request).then(function (cached) {
          return cached || Response.error();
        });
      })
  );
});
