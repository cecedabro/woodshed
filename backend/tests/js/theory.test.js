// Tests for theory.js — pure music theory module.
// Run with: cd backend && node --test tests/js/theory.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  NOTE_NAMES,
  TUNING,
  SCALES,
  rootIndex,
  scaleNotes,
  midiName,
  inScale,
  degreeOf,
  scaleSummary,
} from "../../app/static/js/theory.js";

// --- NOTE_NAMES ---

test("NOTE_NAMES has 12 sharps-only entries starting at C", () => {
  assert.equal(NOTE_NAMES.length, 12);
  assert.deepEqual(NOTE_NAMES, [
    "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
  ]);
});

// --- TUNING ---

test("TUNING is [40, 45, 50, 55, 59, 64] (E2 A2 D3 G3 B3 E4)", () => {
  assert.deepEqual(TUNING, [40, 45, 50, 55, 59, 64]);
});

// --- SCALES: ids match the expected list from T102 ---

test("SCALES ids equal the list: major, minor, major_pentatonic, minor_pentatonic, blues, dorian, mixolydian, phrygian, lydian, harmonic_minor", () => {
  const expectedIds = [
    "major",
    "minor",
    "major_pentatonic",
    "minor_pentatonic",
    "blues",
    "dorian",
    "mixolydian",
    "phrygian",
    "lydian",
    "harmonic_minor",
  ];
  assert.equal(SCALES.length, expectedIds.length);
  SCALES.forEach((s, i) => {
    assert.equal(s.id, expectedIds[i], `SCALES[${i}].id`);
  });
});

// --- SCALES: every scale has steps[0] === 0 and strictly increasing steps below 12 ---

test("every scale has steps[0] === 0 and strictly increasing steps below 12", () => {
  for (const scale of SCALES) {
    assert.equal(scale.steps[0], 0, `${scale.id}: steps[0] must be 0`);
    for (let i = 1; i < scale.steps.length; i++) {
      assert.ok(
        scale.steps[i] > scale.steps[i - 1],
        `${scale.id}: steps must be strictly increasing (${scale.steps[i - 1]} → ${scale.steps[i]})`,
      );
      assert.ok(
        scale.steps[i] < 12,
        `${scale.id}: step ${i} value ${scale.steps[i]} must be < 12`,
      );
    }
  }
});

// --- rootIndex ---

test('rootIndex("A") === 9', () => {
  assert.equal(rootIndex("A"), 9);
});

test('rootIndex("C") === 0', () => {
  assert.equal(rootIndex("C"), 0);
});

test('rootIndex("C#") === 1', () => {
  assert.equal(rootIndex("C#"), 1);
});

test('rootIndex("B") === 11', () => {
  assert.equal(rootIndex("B"), 11);
});

test('rootIndex("H") === 11 (German convention)', () => {
  assert.equal(rootIndex("H"), 11);
});

test('rootIndex("X") === -1 (unknown)', () => {
  assert.equal(rootIndex("X"), -1);
});

test('rootIndex("") === -1 (empty)', () => {
  assert.equal(rootIndex(""), -1);
});

// --- scaleNotes ---

test('scaleNotes("A","minor_pentatonic") === ["A","C","D","E","G"]', () => {
  assert.deepEqual(scaleNotes("A", "minor_pentatonic"), ["A", "C", "D", "E", "G"]);
});

test('scaleNotes("E","blues") === ["E","G","A","A#","B","D"]', () => {
  assert.deepEqual(scaleNotes("E", "blues"), ["E", "G", "A", "A#", "B", "D"]);
});

test('scaleNotes("C","major") === ["C","D","E","F","G","A","B"]', () => {
  assert.deepEqual(scaleNotes("C", "major"), ["C", "D", "E", "F", "G", "A", "B"]);
});

test('scaleNotes("F#","major") === ["F#","G#","A#","B","C#","D#","F"]', () => {
  assert.deepEqual(scaleNotes("F#", "major"), ["F#", "G#", "A#", "B", "C#", "D#", "F"]);
});

test('scaleNotes("A","nope") === [] (unknown scale)', () => {
  assert.deepEqual(scaleNotes("A", "nope"), []);
});

test('scaleNotes("X","major") === [] (unknown root)', () => {
  assert.deepEqual(scaleNotes("X", "major"), []);
});

// --- midiName ---

test('midiName(40) → {name:"E", octave:2}', () => {
  assert.deepEqual(midiName(40), { name: "E", octave: 2 });
});

test('midiName(60) → {name:"C", octave:4}', () => {
  assert.deepEqual(midiName(60), { name: "C", octave: 4 });
});

test('midiName(69) → {name:"A", octave:4}', () => {
  assert.deepEqual(midiName(69), { name: "A", octave: 4 });
});

test('midiName(61) → {name:"C#", octave:4}', () => {
  assert.deepEqual(midiName(61), { name: "C#", octave: 4 });
});

// --- inScale ---

test("inScale(69, 'A', 'major') → true (A is root of A major)", () => {
  assert.ok(inScale(69, "A", "major"));
});

test("inScale(67, 'A', 'major') → true (pc 7 = G is in A major)", () => {
  assert.ok(inScale(67, "A", "major"));
});

test("inScale(40, 'E', 'blues') → false (pc 4 = E is not in E blues [0,3,5,6,7,10])", () => {
  assert.equal(inScale(40, "E", "blues"), false);
});

test("inScale(42, 'E', 'blues') → true (pc 6 = F# is in E blues)", () => {
  assert.ok(inScale(42, "E", "blues"));
});

// --- degreeOf ---

test("degreeOf(69, 'A', 'major') → 1 (A=pc9 is root, interval 0, steps[0]=0 → degree 1)", () => {
  assert.equal(degreeOf(69, "A", "major"), 1);
});

test("degreeOf(71, 'A', 'major') → 2 (B=pc11, interval 2, steps[1]=2 → degree 2)", () => {
  assert.equal(degreeOf(71, "A", "major"), 2);
});

test("degreeOf(76, 'A', 'major') → 5 (F#=pc4, interval 7, steps[4]=7 → degree 5)", () => {
  assert.equal(degreeOf(76, "A", "major"), 5);
});

test("degreeOf(67, 'A', 'major') → null (G=pc7, interval 10, not in A major steps)", () => {
  assert.equal(degreeOf(67, "A", "major"), null);
});

// --- scaleSummary ---

test("scaleSummary('A','minor_pentatonic') → 'A minor pentatonic: A C D E G'", () => {
  assert.equal(
    scaleSummary("A", "minor_pentatonic"),
    "A minor pentatonic: A C D E G",
  );
});

test("scaleSummary('C','major') → 'C major: C D E F G A B'", () => {
  assert.equal(
    scaleSummary("C", "major"),
    "C major: C D E F G A B",
  );
});

test("scaleSummary('X','major') → '' (unknown root)", () => {
  assert.equal(scaleSummary("X", "major"), "");
});

test("scaleSummary('A','nope') → '' (unknown scale)", () => {
  assert.equal(scaleSummary("A", "nope"), "");
});
