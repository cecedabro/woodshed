// Loaded on every page: registers the service worker (SPEC 10.3).
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

// Forms with data-confirm ask first (no inline handlers: the CSP forbids them).
document.addEventListener("submit", (event) => {
  const message = event.target?.dataset?.confirm;
  if (message && !window.confirm(message)) event.preventDefault();
});
