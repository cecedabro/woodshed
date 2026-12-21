// Tests for fretboard.js — pure fretboard maths.
// Run with: cd backend && node --test tests/js/fretboard.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { fretPositions, positionsFor, fretboardModel, fretX, stringY } from "../../app/static/js/fretboard.js";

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

// --- fretboardModel L03: strings + frets ---

test('fretboardModel([]) width 720, height 170', () => {
  const m = fretboardModel([], 12);
  assert.equal(m.width, 720);
  assert.equal(m.height, 170);
});

test('fretboardModel([]) has 6 string shapes', () => {
  const m = fretboardModel([], 12);
  const strings = m.shapes.filter((s) => s.kind === "string");
  assert.equal(strings.length, 6);
});

test('string with y1 === 20 and string with y1 === 150 exist', () => {
  const m = fretboardModel([], 12);
  const strings = m.shapes.filter((s) => s.kind === "string");
  const y1s = strings.map((s) => s.y1);
  assert.ok(y1s.includes(20));
  assert.ok(y1s.includes(150));
});

test('fretboardModel([]) has 13 fret shapes (maxFret 12)', () => {
  const m = fretboardModel([], 12);
  const frets = m.shapes.filter((s) => s.kind === "fret");
  assert.equal(frets.length, 13);
});

test('first fret cls contains "fb-nut"', () => {
  const m = fretboardModel([], 12);
  const frets = m.shapes.filter((s) => s.kind === "fret");
  assert.ok(frets[0].cls.includes("fb-nut"));
});

test('fret k has x1 === 30 + k * fw (tolerance 1e-9)', () => {
  const maxFret = 12;
  const fw = (720 - 40) / maxFret;
  const m = fretboardModel([], maxFret);
  const frets = m.shapes.filter((s) => s.kind === "fret");
  for (let k = 0; k <= maxFret; k++) {
    const expected = 30 + k * fw;
    assert.ok(
      Math.abs(frets[k].x1 - expected) < 1e-9,
      `fret ${k}: x1=${frets[k].x1} expected ${expected}`
    );
  }
});

test('fretboardModel(fretPositions("A","minor_pentatonic",12)) kinds are dot, fret, inlay, string', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, 12);
  const kinds = new Set(m.shapes.map((s) => s.kind));
  assert.deepEqual([...kinds].sort(), ["dot", "fret", "inlay", "string"]);
});

// --- fretboardModel L04: inlays ---

test('fretboardModel([], 12) has 6 inlay shapes', () => {
  const m = fretboardModel([], 12);
  const inlays = m.shapes.filter((s) => s.kind === "inlay");
  assert.equal(inlays.length, 6);
});

test('fretboardModel([], 15) has 7 inlay shapes', () => {
  const m = fretboardModel([], 15);
  const inlays = m.shapes.filter((s) => s.kind === "inlay");
  assert.equal(inlays.length, 7);
});

test('fretboardModel([], 4) has 1 inlay shape', () => {
  const m = fretboardModel([], 4);
  const inlays = m.shapes.filter((s) => s.kind === "inlay");
  assert.equal(inlays.length, 1);
});

test('fret-12 inlays have cy 59 and 111', () => {
  const m = fretboardModel([], 15);
  const inlays = m.shapes.filter((s) => s.kind === "inlay");
  const cy12 = inlays.filter((i) => Math.abs(i.cx - fretX(12, 15)) < 1e-9);
  assert.equal(cy12.length, 2);
  const cys = cy12.map((i) => i.cy).sort((a, b) => a - b);
  assert.deepEqual(cys, [59, 111]);
});

test('inlay shapes have kind "inlay", cx from fretX, cy, r 4, cls "fb-inlay"', () => {
  const m = fretboardModel([], 12);
  const inlays = m.shapes.filter((s) => s.kind === "inlay");
  assert.ok(inlays.length > 0);
  for (const i of inlays) {
    assert.equal(i.kind, "inlay");
    assert.equal(i.r, 4);
    assert.equal(i.cls, "fb-inlay");
    assert.equal(typeof i.cx, "number");
    assert.equal(typeof i.cy, "number");
  }
});

// --- fretboardModel L05: dots ---

test('fretboardModel(fretPositions("A","minor_pentatonic",12), 12) has 35 dots', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, 12);
  const dots = m.shapes.filter((s) => s.kind === "dot");
  assert.equal(dots.length, 35);
});

test('fretboardModel(fretPositions("A","minor_pentatonic",12), 12) has 7 fb-dot is-root', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, 12);
  const dots = m.shapes.filter((s) => s.kind === "dot" && s.cls.includes("is-root"));
  assert.equal(dots.length, 7);
});

test('{string:5,fret:0} dot has cx 15, cy 20', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, 12);
  const dots = m.shapes.filter((s) => s.kind === "dot");
  const d = dots.find((dd) => dd.cx === 15 && dd.cy === 20);
  assert.ok(d);
});

test('{string:0,fret:5} dot has cx 30 + 4.5*fw, cy 150', () => {
  const maxFret = 12;
  const fw = (720 - 40) / maxFret;
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, maxFret);
  const dots = m.shapes.filter((s) => s.kind === "dot");
  const expectedCx = 30 + 4.5 * fw;
  const d = dots.find((dd) => Math.abs(dd.cx - expectedCx) < 1e-9 && dd.cy === 150);
  assert.ok(d);
});

test('labels "note" → "A" for a root dot, "degree" → "1", "none" → ""', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const rootDotsNote = fretboardModel(pos, 12, "note").shapes.filter((s) => s.kind === "dot" && s.cls.includes("is-root"));
  const rootDotsDegree = fretboardModel(pos, 12, "degree").shapes.filter((s) => s.kind === "dot" && s.cls.includes("is-root"));
  const rootDotsNone = fretboardModel(pos, 12, "none").shapes.filter((s) => s.kind === "dot" && s.cls.includes("is-root"));
  assert.equal(rootDotsNote[0].label, "A");
  assert.equal(rootDotsDegree[0].label, "1");
  assert.equal(rootDotsNone[0].label, "");
});

test('each dot midi equals its position midi', () => {
  const pos = fretPositions("A", "minor_pentatonic", 12);
  const m = fretboardModel(pos, 12);
  const dots = m.shapes.filter((s) => s.kind === "dot");
  for (let i = 0; i < dots.length; i++) {
    assert.equal(dots[i].midi, pos[i].midi, `dot ${i} midi mismatch`);
  }
});

test('labels "note" gives every dot its note name, not only the roots', () => {
  const m = fretboardModel(fretPositions("A", "minor_pentatonic", 12), 12, "note");
  const dots = m.shapes.filter((s) => s.kind === "dot");
  assert.ok(dots.every((d) => d.label !== ""));
  assert.ok(dots.some((d) => d.label === "C"));
});
