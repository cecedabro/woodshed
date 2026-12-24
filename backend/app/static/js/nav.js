// Page switches that feel like an app (SPEC 12.5). A classic script in <head>, so the
// `pagereveal` listener exists before the first frame of the new page is drawn.
//
// The browser animates the switch itself (cross-document view transitions); this file only
// says which way: push (slide in), back (slide out) or tab (quick fade). A page reached any
// other way (swipe back, reload, a redirect) switches without our animation.
(function () {
  const KEY = "woodshed-nav";
  const MAX_AGE = 10000; // ms; an older direction belongs to a page switch that never happened

  let changed = false; // this page changed something, so the previous page may be out of date

  function direction(link, here) {
    if (link.hasAttribute("data-back")) return "back";
    if (link.closest(".tabbar")) {
      // The lit tab, tapped from a page deeper in it, goes back to the tab's first page.
      const current = link.getAttribute("aria-current") === "page";
      return current && link.pathname !== here.pathname ? "back" : "tab";
    }
    if (link.closest(".segmented")) return "tab";
    return "push";
  }

  // Real "back" is instant and keeps the scroll position, but only right when the page the
  // link names is the one we came from. The runner's result changes Home, so it reloads.
  function canGoBack(link, here, referrer) {
    if (changed || here.pathname.startsWith("/run") || !referrer) return false;
    const from = new URL(referrer);
    return from.origin === here.origin && from.pathname === link.pathname;
  }

  // Pages worth fetching while the finger is still down (SPEC 12.8); sw.js does the fetching.
  function fetchAhead(link, here) {
    if (link.origin !== here.origin || link.target === "_blank" || link.hasAttribute("download")) {
      return false;
    }
    if (/^\/(run|media|static)\//.test(link.pathname)) return false;
    return link.pathname !== here.pathname || link.search !== here.search;
  }

  function remember(dir) {
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ dir, at: Date.now() }));
    } catch {
      // Private mode without storage: the page just switches without an animation.
    }
  }

  function recall() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(KEY));
      sessionStorage.removeItem(KEY);
      return saved && Date.now() - saved.at < MAX_AGE ? saved.dir : null;
    } catch {
      return null;
    }
  }

  function onClick(event) {
    if (event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest?.("a[href]");
    if (!link || link.target === "_blank" || link.hasAttribute("download")) return;
    if (link.origin !== location.origin) return;
    const samePage = link.pathname === location.pathname && link.search === location.search;
    if (samePage && link.hash) return;
    if (samePage && link.closest(".tabbar")) {
      event.preventDefault();
      scrollTo({ top: 0, behavior: "smooth" });
      return;
    }

    const dir = direction(link, location);
    remember(dir);
    if (dir === "push") link.classList.add("is-pressed");
    if (dir === "back" && canGoBack(link, location, document.referrer)) {
      event.preventDefault();
      history.back();
    }
  }

  function onReveal(event) {
    const dir = recall();
    const transition = event.viewTransition;
    if (!transition) return;
    transition.ready.catch(() => {}); // rejected when skipped
    if (!dir) {
      transition.skipTransition();
      return;
    }
    const root = document.documentElement;
    root.dataset.nav = dir;
    const done = () => delete root.dataset.nav;
    transition.finished.then(done, done);
  }

  // The light behind a touched bar icon (SPEC 12.6). iOS applies :active late and drops it at
  // once on a quick tap, so the light gets its own class and a shortest time to be seen.
  const GLOW_MIN = 90; // ms
  let touched = null;
  let touchedAt = 0;

  function onTouch(event) {
    onRelease();
    const link = event.target.closest?.("a[href]");
    if (link && fetchAhead(link, location)) {
      const goesBack = link.hasAttribute("data-back") && canGoBack(link, location, document.referrer);
      const url = link.href.split("#")[0];
      if (!goesBack) navigator.serviceWorker?.controller?.postMessage({ ahead: url });
    }
    touched = event.target.closest?.(".navbar-action, .tab") ?? null;
    if (!touched) return;
    touchedAt = Date.now();
    touched.classList.add("is-touched");
  }

  function onRelease() {
    if (!touched) return;
    const el = touched;
    touched = null;
    const left = GLOW_MIN - (Date.now() - touchedAt);
    setTimeout(() => el !== touched && el.classList.remove("is-touched"), Math.max(0, left));
  }

  // Back from the browser's memory: the row that was tapped is still lit; let it fade out.
  function onShow(event) {
    if (!event.persisted) return;
    for (const el of document.querySelectorAll(".is-pressed")) {
      el.classList.remove("is-pressed");
      el.classList.add("was-pressed");
      el.addEventListener("animationend", () => el.classList.remove("was-pressed"), { once: true });
    }
  }

  document.addEventListener("click", onClick);
  document.addEventListener("pointerdown", onTouch);
  document.addEventListener("pointerup", onRelease);
  document.addEventListener("pointercancel", onRelease); // the touch became a scroll
  document.addEventListener("submit", (event) => {
    if (event.target.method === "post") changed = true;
  });
  document.addEventListener("htmx:afterRequest", (event) => {
    if (event.detail.requestConfig?.verb !== "get") changed = true;
  });
  document.addEventListener("htmx:pushedIntoHistory", () => {
    changed = true;
  });
  // iOS only applies :active styles when the page listens for touches.
  document.addEventListener("touchstart", () => {}, { passive: true });
  addEventListener("pagereveal", onReveal);
  addEventListener("pageshow", onShow);

  globalThis.woodshedNav = { direction, canGoBack, fetchAhead }; // for the tests
})();
