// Tests for fretboard.js — pure fretboard maths.
// Run with: cd backend && node --test tests/js/fretboard.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { fretPositions, positionsFor } from "../../app/static/js/fretboard.js";

// --- fretPositions: A minor_pentatonic, 12 frets ---

test('fretPositions("A","minor_pentatonic",12) has 35 entries', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  assert.equal(pos.length, 35);
});

test('fretPositions("A","minor_pentatonic",12) has 7 with isRoot', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const roots = pos.filter((p) => p.isRoot);
  assert.equal(roots.length, 7);
});

test('roots as [string, fret] are [0,5] [1,0] [1,12] [2,7] [3,2] [4,10] [5,5]', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const roots = pos.filter((p) => p.isRoot);
  const pairs = roots.map((p) => [p.string, p.fret]);
  assert.deepEqual(pairs, [[0, 5], [1, 0], [1, 12], [2, 7], [3, 2], [4, 10], [5, 5]]);
});

test('first entry deepEquals {string:0, fret:0, midi:40, note:"E", degree:4, isRoot:false}', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const first = pos[0];
  assert.deepEqual(first, { string: 0, fret: 0, midi: 40, note: "E", degree: 4, isRoot: false });
});

test('with maxFret 15 every fret is ≤ 15', () => {
  const pos = fretPositions("A", "minor_pentatonic", 15);
  for (const p of pos) {
    assert.ok(p.fret <= 15, `fret ${p.fret} > 15 on string ${p.string}`);
  }
});

test('fretPositions("C","major",12) has 48 entries', () => {
  const pos = fretPositions("C", "major", 12);
  assert.equal(pos.length, 48);
});

test('fretPositions("E","blues",12) has 42 entries', () => {
  const pos = fretPositions("E", "blues", 12);
  assert.equal(pos.length, 42);
});

test('fretPositions("A","nope",12) is []', () => {
  const pos = fretPositions("A", "nope", 12);
  assert.deepEqual(pos, []);
});

// --- positionsFor ---

test('positionsFor(40) deepEquals [{string:0,fret:0}]', () => {
  const pos = positionsFor(40);
  assert.deepEqual(pos, [{ string: 0, fret: 0 }]);
});

test('positionsFor(64) deepEquals [{string:2,fret:14},{string:3,fret:9},{string:4,fret:5},{string:5,fret:0}]', () => {
  const pos = positionsFor(64);
  assert.deepEqual(pos, [
    { string: 2, fret: 14 },
    { string: 3, fret: 9 },
    { string: 4, fret: 5 },
    { string: 5, fret: 0 },
  ]);
});

test('positionsFor(30) is []', () => {
  const pos = positionsFor(30);
  assert.deepEqual(pos, []);
});

test('positionsFor(64, 5) deepEquals [{string:4,fret:5},{string:5,fret:0}]', () => {
  const pos = positionsFor(64, 5);
  assert.deepEqual(pos, [{ string: 4, fret: 5 }, { string: 5, fret: 0 }]);
});
