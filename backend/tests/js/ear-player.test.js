// Tests for clampRate, formatTime, and RATES in ear-player.js.
// Run with: cd backend && node --test tests/js/ear-player.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { RATES, clampRate, formatTime, addMarker, removeMarker, loadMarkers, saveMarkers, markerRows } from "../../app/static/js/ear-player.js";

test("RATES deepEquals [0.5,0.6,0.7,0.8,0.9,1]", () => {
  assert.deepStrictEqual(RATES, [0.5, 0.6, 0.7, 0.8, 0.9, 1]);
});

test("clampRate(0.1) -> 0.25", () => {
  assert.strictEqual(clampRate(0.1), 0.25);
});

test("clampRate(2) -> 1.5", () => {
  assert.strictEqual(clampRate(2), 1.5);
});

test("clampRate(0.756) -> 0.76", () => {
  assert.strictEqual(clampRate(0.756), 0.76);
});

test("clampRate(0.8) -> 0.8", () => {
  assert.strictEqual(clampRate(0.8), 0.8);
});

test("clampRate(NaN) -> 1", () => {
  assert.strictEqual(clampRate(NaN), 1);
});

test("formatTime(75.9) -> '1:15'", () => {
  assert.strictEqual(formatTime(75.9), "1:15");
});

test("formatTime(5) -> '0:05'", () => {
  assert.strictEqual(formatTime(5), "0:05");
});

test("formatTime(0) -> '0:00'", () => {
  assert.strictEqual(formatTime(0), "0:00");
});

test("formatTime(59.99) -> '0:59'", () => {
  assert.strictEqual(formatTime(59.99), "0:59");
});

test("formatTime(3600) -> '60:00'", () => {
  assert.strictEqual(formatTime(3600), "60:00");
});

test("formatTime(-3) -> '0:00'", () => {
  assert.strictEqual(formatTime(-3), "0:00");
});

test("formatTime(NaN) -> '0:00'", () => {
  assert.strictEqual(formatTime(NaN), "0:00");
});

test("addMarker([], 12.34, '  Solo ') -> [{t:12.3,label:'Solo'}]", () => {
  assert.deepStrictEqual(addMarker([], 12.34, "  Solo "), [{ t: 12.3, label: "Solo" }]);
});

test("addMarker([], 5, '') -> [{t:5,label:'Mark'}]", () => {
  assert.deepStrictEqual(addMarker([], 5, ""), [{ t: 5, label: "Mark" }]);
});

test("addMarker([], 5, '   ') -> [{t:5,label:'Mark'}]", () => {
  assert.deepStrictEqual(addMarker([], 5, "   "), [{ t: 5, label: "Mark" }]);
});

test("addMarker([{t:12.3,label:'x'}], 5, 'y') gives [5, 12.3] order", () => {
  assert.deepStrictEqual(addMarker([{ t: 12.3, label: "x" }], 5, "y"), [{ t: 5, label: "y" }, { t: 12.3, label: "x" }]);
});

test("addMarker([{t:12.3,label:'x'}], 12.5, 'y') replaces label, keeps length 1", () => {
  const list = [{ t: 12.3, label: "x" }];
  const result = addMarker(list, 12.5, "y");
  assert.strictEqual(result.length, 1);
  assert.strictEqual(result[0].t, 12.3);
  assert.strictEqual(result[0].label, "y");
  assert.strictEqual(list.length, 1);
  assert.strictEqual(list[0].label, "x");
});

test("addMarker does not change frozen input array", () => {
  const frozen = Object.freeze([{ t: 12.3, label: "x" }]);
  const result = addMarker(frozen, 5, "y");
  assert.strictEqual(result.length, 2);
  assert.strictEqual(frozen.length, 1);
});

test("addMarker 20 markers at t 0..19 plus one at 50 -> length stays 20", () => {
  let list = [];
  for (let i = 0; i < 20; i++) {
    list = addMarker(list, i, `m${i}`);
  }
  assert.strictEqual(list.length, 20);
  const result = addMarker(list, 50, "m50");
  assert.strictEqual(result.length, 20);
});

test("removeMarker(list, 0) drops first, input unchanged", () => {
  const list = [{ t: 5, label: "a" }, { t: 12.3, label: "b" }];
  const result = removeMarker(list, 0);
  assert.strictEqual(result.length, 1);
  assert.strictEqual(result[0].t, 12.3);
  assert.strictEqual(list.length, 2);
});

test("removeMarker(list, 9) on 2-item list returns same list", () => {
  const list = [{ t: 5, label: "a" }, { t: 12.3, label: "b" }];
  const result = removeMarker(list, 9);
  assert.strictEqual(result, list);
});

// --- loadMarkers / saveMarkers / markerRows (L19) ---

test("saveMarkers + loadMarkers round-trip for attachment 7", () => {
  const store = { data: {} };
  store.getItem = (k) => store.data[k];
  store.setItem = (k, v) => { store.data[k] = v; };
  const markers = [{ t: 12.3, label: "Intro" }, { t: 45, label: "Solo" }];
  saveMarkers(store, 7, markers);
  const loaded = loadMarkers(store, 7);
  assert.deepStrictEqual(loaded, markers);
});

test("loadMarkers empty storage -> []", () => {
  const store = { getItem: () => null };
  assert.deepStrictEqual(loadMarkers(store, 7), []);
});

test("loadMarkers stored 'not json' -> []", () => {
  const store = { getItem: () => "not json" };
  assert.deepStrictEqual(loadMarkers(store, 7), []);
});

test("loadMarkers stored '{}' -> []", () => {
  const store = { getItem: () => "{}" };
  assert.deepStrictEqual(loadMarkers(store, 7), []);
});

test("loadMarkers stored t is string -> []", () => {
  const store = { getItem: () => '[{"t":"x","label":"a"}]' };
  assert.deepStrictEqual(loadMarkers(store, 7), []);
});

test("loadMarkers stored missing label -> []", () => {
  const store = { getItem: () => '[{"t":1}]' };
  assert.deepStrictEqual(loadMarkers(store, 7), []);
});

test("markerRows([{t:12,label:'Intro'},{t:65,label:'Solo'}])", () => {
  const list = [{ t: 12, label: "Intro" }, { t: 65, label: "Solo" }];
  const result = markerRows(list);
  assert.deepStrictEqual(result, [
    { index: 0, label: "Intro", time: "0:12" },
    { index: 1, label: "Solo", time: "1:05" },
  ]);
});
