// Tests for jam-prefs.js — loadPrefs / savePrefs.
// Run with: cd backend && node --test tests/js/jam-prefs.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { loadPrefs, savePrefs, KEY, DEFAULTS } from "../../app/static/js/jam-prefs.js";

function makeStorage() {
  const map = new Map();
  return {
    getItem(key) { return map.get(key) ?? null; },
    setItem(key, value) { map.set(key, value); },
  };
}

// --- defaults ---

test("loadPrefs with empty storage returns DEFAULTS", () => {
  const storage = makeStorage();
  const result = loadPrefs(storage);
  assert.deepEqual(result, DEFAULTS);
});

test("loadPrefs with null key returns DEFAULTS", () => {
  const storage = makeStorage();
  storage.setItem(KEY, null);
  const result = loadPrefs(storage);
  assert.deepEqual(result, DEFAULTS);
});

// --- savePrefs writes under woodshed_jam ---

test("savePrefs writes under woodshed_jam", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS });
  const val = storage.getItem(KEY);
  assert.ok(val != null, "storage should have key");
  const parsed = JSON.parse(val);
  assert.deepEqual(parsed, DEFAULTS);
});

test("savePrefs value is valid JSON that round-trips", () => {
  const storage = makeStorage();
  const prefs = { key: "E", progression: "minor_rock", style: "rock", bpm: 120, volume: 0.5 };
  savePrefs(storage, prefs);
  const raw = storage.getItem(KEY);
  const parsed = JSON.parse(raw);
  assert.deepEqual(parsed, prefs);
});

// --- save then load returns same object ---

test("save then load returns the same object", () => {
  const storage = makeStorage();
  const prefs = { key: "G", progression: "mixo_vamp", style: "shuffle", bpm: 100, volume: 0.6 };
  savePrefs(storage, prefs);
  assert.deepEqual(loadPrefs(storage), prefs);
});

// --- bpm validation ---

test("bpm 999 clamps to 240", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, bpm: 999 });
  const result = loadPrefs(storage);
  assert.equal(result.bpm, 240);
});

test("bpm 10 clamps to 40", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, bpm: 10 });
  const result = loadPrefs(storage);
  assert.equal(result.bpm, 40);
});

test("bpm \"x\" (not a number) falls back to 90", () => {
  const storage = makeStorage();
  storage.setItem(KEY, JSON.stringify({ ...DEFAULTS, bpm: "x" }));
  const result = loadPrefs(storage);
  assert.equal(result.bpm, 90);
});

// --- key validation ---

test("key \"H\" (not in NOTE_NAMES) falls back to \"A\"", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, key: "H", bpm: 120 });
  const result = loadPrefs(storage);
  assert.equal(result.key, "A");
  assert.equal(result.bpm, 120);
});

test("valid key \"D\" is kept", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, key: "D" });
  const result = loadPrefs(storage);
  assert.equal(result.key, "D");
});

// --- progression validation ---

test("progression \"nope\" falls back to \"blues12\"", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, progression: "nope" });
  const result = loadPrefs(storage);
  assert.equal(result.progression, "blues12");
});

test("valid progression \"minor_rock\" is kept", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, progression: "minor_rock" });
  const result = loadPrefs(storage);
  assert.equal(result.progression, "minor_rock");
});

// --- style validation ---

test("style \"swing\" falls back to \"shuffle\"", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, style: "swing" });
  const result = loadPrefs(storage);
  assert.equal(result.style, "shuffle");
});

test("valid style \"rock\" is kept", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, style: "rock" });
  const result = loadPrefs(storage);
  assert.equal(result.style, "rock");
});

// --- volume validation ---

test("volume 3 clamps to 1", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, volume: 3 });
  const result = loadPrefs(storage);
  assert.equal(result.volume, 1);
});

test("volume -1 clamps to 0", () => {
  const storage = makeStorage();
  savePrefs(storage, { ...DEFAULTS, volume: -1 });
  const result = loadPrefs(storage);
  assert.equal(result.volume, 0);
});

// --- bad JSON ---

test("bad JSON \"{{bad\" returns defaults", () => {
  const storage = makeStorage();
  storage.setItem(KEY, "{\"bad");
  const result = loadPrefs(storage);
  assert.deepEqual(result, DEFAULTS);
});
