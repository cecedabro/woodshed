// Tests for groove.js — bassMidi and voicing (L09).
// Run with: cd backend && node --test tests/js/groove.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { bassMidi, voicing } from "../../app/static/js/groove.js";

// --- bassMidi ---

test("bassMidi(9,0) is 33", () => {
  assert.equal(bassMidi(9, 0), 33);
});

test("bassMidi(4,0) is 28", () => {
  assert.equal(bassMidi(4, 0), 28);
});

test("bassMidi(5,0) is 29", () => {
  assert.equal(bassMidi(5, 0), 29);
});

test("bassMidi(3,0) is 39", () => {
  assert.equal(bassMidi(3, 0), 39);
});

test("bassMidi(0,0) is 36", () => {
  assert.equal(bassMidi(0, 0), 36);
});

test("bassMidi(9,7) is 40", () => {
  assert.equal(bassMidi(9, 7), 40);
});

// --- voicing ---

test('voicing({pc:9, quality:"7"}) deepEquals [57,61,64,67]', () => {
  assert.deepEqual(voicing({ pc: 9, quality: "7" }), [57, 61, 64, 67]);
});

test('voicing({pc:0, quality:"m"}) deepEquals [48,51,55]', () => {
  assert.deepEqual(voicing({ pc: 0, quality: "m" }), [48, 51, 55]);
});

test('voicing({pc:11, quality:"m7"}) deepEquals [59,62,66,69]', () => {
  assert.deepEqual(voicing({ pc: 11, quality: "m7" }), [59, 62, 66, 69]);
});

test('voicing({pc:5, quality:"unknown"}) returns []', () => {
  assert.deepEqual(voicing({ pc: 5, quality: "unknown" }), []);
});
