// Tests for clampRate, formatTime, and RATES in ear-player.js.
// Run with: cd backend && node --test tests/js/ear-player.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { RATES, clampRate, formatTime } from "../../app/static/js/ear-player.js";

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
