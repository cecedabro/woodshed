// Tests for looper.js — A–B loop state module.
// Run with: cd backend && node --test tests/js/looper.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { createLooper } from "../../app/static/js/looper.js";

test("new looper: a and b null, active() false, wrap(5) null", () => {
  const l = createLooper();
  assert.equal(l.a, null);
  assert.equal(l.b, null);
  assert.equal(l.active(), false);
  assert.equal(l.wrap(5), null);
});

test("setB before setA returns false", () => {
  const l = createLooper();
  assert.equal(l.setB(5), false);
});

test("setB(10.4) with a=10 returns false, b still null", () => {
  const l = createLooper();
  l.setA(10);
  assert.equal(l.setB(10.4), false);
  assert.equal(l.b, null);
});

test("setB(14) with a=10 returns true and active() true", () => {
  const l = createLooper();
  l.setA(10);
  assert.equal(l.setB(14), true);
  assert.equal(l.b, 14);
  assert.equal(l.active(), true);
});

test("wrap(13.99) null, wrap(14) returns 10, wrap(20) returns 10", () => {
  const l = createLooper();
  l.setA(10);
  l.setB(14);
  assert.equal(l.wrap(13.99), null);
  assert.equal(l.wrap(14), 10);
  assert.equal(l.wrap(20), 10);
});

test("setA(13.8) clears b and wrap(99) is null", () => {
  const l = createLooper();
  l.setA(10);
  l.setB(14);
  l.setA(13.8);
  assert.equal(l.b, null);
  assert.equal(l.active(), false);
  assert.equal(l.wrap(99), null);
});

test("from a=10, b=14 setA(8) keeps b=14", () => {
  const l = createLooper();
  l.setA(10);
  l.setB(14);
  l.setA(8);
  assert.equal(l.b, 14);
  assert.equal(l.active(), true);
  assert.equal(l.wrap(99), 8);
});

test("clear() makes both null", () => {
  const l = createLooper();
  l.setA(10);
  l.setB(14);
  assert.equal(l.active(), true);
  l.clear();
  assert.equal(l.a, null);
  assert.equal(l.b, null);
  assert.equal(l.active(), false);
  assert.equal(l.wrap(100), null);
});
