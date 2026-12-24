// nav.js: which way a page switch goes. It is a classic script, so it runs in a vm here.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../../app/static/js/nav.js", import.meta.url), "utf8");

function load() {
  const listeners = {};
  const on = (type, fn) => (listeners[type] = fn);
  const context = vm.createContext({ document: { addEventListener: on }, addEventListener: on, URL, setTimeout });
  vm.runInContext(source, context);
  return { ...context.woodshedNav, listeners };
}

const link = (pathname, { back, inside, current } = {}) => ({
  pathname,
  hasAttribute: (name) => name === "data-back" && Boolean(back),
  getAttribute: (name) => (name === "aria-current" && current ? "page" : null),
  closest: (selector) => (selector === inside ? {} : null),
});
const at = (pathname) => ({ pathname, origin: "https://w" });

test("rows push, back links go back, tabs and segments switch", () => {
  const { direction } = load();
  assert.equal(direction(link("/items/1"), at("/library")), "push");
  assert.equal(direction(link("/library", { back: true }), at("/items/1")), "back");
  assert.equal(direction(link("/routines", { inside: ".tabbar" }), at("/library")), "tab");
  assert.equal(direction(link("/library", { inside: ".segmented" }), at("/library")), "tab");
});

test("the lit tab goes back to its first page from a deeper one", () => {
  const { direction } = load();
  const library = link("/library", { inside: ".tabbar", current: true });
  assert.equal(direction(library, at("/items/1")), "back");
});

test("real back only to the page we came from", () => {
  const { canGoBack } = load();
  const library = link("/library");
  assert.equal(canGoBack(library, at("/items/1"), "https://w/library?q=dog"), true);
  assert.equal(canGoBack(library, at("/items/1"), "https://w/items/1/edit"), false);
  assert.equal(canGoBack(library, at("/items/1"), "https://other/library"), false);
  assert.equal(canGoBack(library, at("/items/1"), ""), false);
  assert.equal(canGoBack(link("/"), at("/run/3"), "https://w/"), false);
});

test("after a change the previous page is loaded again", () => {
  const { canGoBack, listeners } = load();
  const library = link("/library");
  listeners["htmx:afterRequest"]({ detail: { requestConfig: { verb: "get" } } });
  assert.equal(canGoBack(library, at("/items/1"), "https://w/library"), true);
  listeners["htmx:afterRequest"]({ detail: { requestConfig: { verb: "post" } } });
  assert.equal(canGoBack(library, at("/items/1"), "https://w/library"), false);
});

test("a touched bar icon lights up, and a quick tap stays lit long enough to see", async () => {
  const { listeners } = load();
  const lit = new Set();
  const icon = { classList: { add: (c) => lit.add(c), remove: (c) => lit.delete(c) } };
  const target = { closest: (s) => (s === ".navbar-action, .tab" ? icon : null) };
  listeners.pointerdown({ target });
  assert.ok(lit.has("is-touched"));
  listeners.pointerup();
  await new Promise((r) => setTimeout(r, 20));
  assert.ok(lit.has("is-touched"));
  await new Promise((r) => setTimeout(r, 120));
  assert.ok(!lit.has("is-touched"));
});

test("a touch that turns into a scroll lets the light go", async () => {
  const { listeners } = load();
  const lit = new Set();
  const icon = { classList: { add: (c) => lit.add(c), remove: (c) => lit.delete(c) } };
  listeners.pointerdown({ target: { closest: (s) => (s === ".navbar-action, .tab" ? icon : null) } });
  listeners.pointercancel();
  await new Promise((r) => setTimeout(r, 120));
  assert.equal(lit.size, 0);
});

test("fetches ahead only pages of the app that are not already open", () => {
  const { fetchAhead } = load();
  const here = { origin: "https://w", pathname: "/library", search: "" };
  const to = (pathname, extra = {}) => ({
    origin: "https://w", pathname, search: "", target: "", hasAttribute: () => false, ...extra,
  });
  assert.equal(fetchAhead(to("/items/1"), here), true);
  assert.equal(fetchAhead(to("/library", { search: "?kind=song" }), here), true);
  assert.equal(fetchAhead(to("/library"), here), false);
  assert.equal(fetchAhead(to("/run/3"), here), false);
  assert.equal(fetchAhead(to("/media/pdf/3"), here), false);
  assert.equal(fetchAhead(to("/x", { origin: "https://other" }), here), false);
  assert.equal(fetchAhead(to("/items/1", { target: "_blank" }), here), false);
});
