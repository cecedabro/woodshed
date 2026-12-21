// Loaded on every page: registers the service worker (SPEC 10.3).
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
