// sw.js: pages fetched ahead are used once, only while fresh, and never after a save.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../../app/static/sw.js", import.meta.url), "utf8");
const PAGE = "https://w/items/1";

function load(answer = { ok: true, redirected: false }) {
  const on = {};
  const clock = { now: 100000 };
  const fetched = [];
  const self = { addEventListener: (type, fn) => (on[type] = fn), location: { origin: "https://w" } };
  const fetch = (what) => {
    fetched.push(what.url ?? what);
    return Promise.resolve(what.url ? "network" : answer);
  };
  vm.runInNewContext(source, { self, fetch, URL, Map, Date: { now: () => clock.now }, caches: {} });
  const touch = (url) => on.message({ data: { ahead: url }, waitUntil() {} });
  const request = (url, extra = {}) => {
    let result = "untouched";
    on.fetch({
      request: { url, method: "GET", mode: "navigate", cache: "default", ...extra },
      respondWith: (r) => (result = r),
    });
    return result;
  };
  return { touch, request, clock, fetched, answer };
}

test("a touched page is handed to the page switch, once", async () => {
  const sw = load();
  sw.touch(PAGE);
  assert.equal(await sw.request(PAGE), sw.answer);
  assert.equal(sw.request(PAGE), "untouched");
});

test("another page, an old one or a reload goes to the server", () => {
  const sw = load();
  sw.touch(PAGE);
  assert.equal(sw.request("https://w/library"), "untouched");
  sw.touch(PAGE);
  assert.equal(sw.request(PAGE, { cache: "reload" }), "untouched");
  sw.touch(PAGE);
  sw.clock.now += 5001;
  assert.equal(sw.request(PAGE), "untouched");
});

test("saving anything drops the page and pauses fetching ahead", () => {
  const sw = load();
  sw.touch(PAGE);
  sw.request("https://w/items/1", { method: "POST" });
  assert.equal(sw.request(PAGE), "untouched");
  sw.touch(PAGE);
  assert.equal(sw.request(PAGE), "untouched");
});

test("a login redirect is followed for real", async () => {
  const sw = load({ ok: true, redirected: true });
  sw.touch(PAGE);
  assert.equal(await sw.request(PAGE), "network");
});

test("other sites are never fetched, versioned files are left to the browser", () => {
  const sw = load();
  sw.touch("https://other/x");
  assert.equal(sw.fetched.length, 0);
  const file = { mode: "no-cors" };
  assert.equal(sw.request("https://w/static/css/tokens.css?v=abc", file), "untouched");
  assert.notEqual(sw.request("https://w/static/js/app.js", file), "untouched");
});
