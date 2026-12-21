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
  scalesQuery,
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

test("inScale(67, 'A', 'major') → false (G=pc7, interval 10 not in A major [0,2,4,5,7,9,11])", () => {
  assert.equal(inScale(67, "A", "major"), false);
});

test("inScale(40, 'E', 'blues') → true (E=pc4, interval 0 is root of E blues)", () => {
  assert.ok(inScale(40, "E", "blues"));
});

test("inScale(42, 'E', 'blues') → false (F#=pc6, interval 2 not in E blues [0,3,5,6,7,10])", () => {
  assert.equal(inScale(42, "E", "blues"), false);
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

// --- inScale: minor_pentatonic A (explicit octave coverage) ---

test("inScale(69, 'A', 'minor_pentatonic') → true (A4 is root, pc=9)", () => {
  assert.ok(inScale(69, "A", "minor_pentatonic"));
});

test("inScale(71, 'A', 'minor_pentatonic') → false (B4, pc=11, not in minor pentatonic)", () => {
  assert.equal(inScale(71, "A", "minor_pentatonic"), false);
});

test("inScale(57, 'A', 'minor_pentatonic') → true (G3, pc=7, other octave)", () => {
  assert.ok(inScale(57, "A", "minor_pentatonic"));
});

test("inScale(64, 'A', 'minor_pentatonic') → true (F4, pc=5)", () => {
  assert.ok(inScale(64, "A", "minor_pentatonic"));
});

// --- degreeOf: A minor_pentatonic ---

test("degreeOf(69, 'A', 'minor_pentatonic') → 1 (A=pc9, interval 0, steps[0]=0)", () => {
  assert.equal(degreeOf(69, "A", "minor_pentatonic"), 1);
});

test("degreeOf(72, 'A', 'minor_pentatonic') → 2 (C=pc0, interval 3, steps[1]=3)", () => {
  assert.equal(degreeOf(72, "A", "minor_pentatonic"), 2);
});

test("degreeOf(67, 'A', 'minor_pentatonic') → 5 (G=pc7, interval 10, steps[4]=10)", () => {
  assert.equal(degreeOf(67, "A", "minor_pentatonic"), 5);
});

test("degreeOf(71, 'A', 'minor_pentatonic') → null (B=pc11, not in minor pentatonic)", () => {
  assert.equal(degreeOf(71, "A", "minor_pentatonic"), null);
});

// --- degreeOf: E blues ---

test("degreeOf(58, 'E', 'blues') → 4 (A#3 is 4th degree of E blues)", () => {
  assert.equal(degreeOf(58, "E", "blues"), 4);
});

// --- Unknown scale: inScale and degreeOf ---

test("inScale(69, 'A', 'nope') → false (unknown scale)", () => {
  assert.equal(inScale(69, "A", "nope"), false);
});

test("degreeOf(69, 'A', 'nope') → null (unknown scale)", () => {
  assert.equal(degreeOf(69, "A", "nope"), null);
});

// --- scaleSummary: E blues and D harmonic minor ---

test("scaleSummary('E','blues') → 'E blues: E G A A# B D'", () => {
  assert.equal(
    scaleSummary("E", "blues"),
    "E blues: E G A A# B D",
  );
});

test("scaleSummary('D','harmonic_minor') → 'D harmonic minor: D E F G A A# C#'", () => {
  assert.equal(
    scaleSummary("D", "harmonic_minor"),
    "D harmonic minor: D E F G A A# C#",
  );
});

// --- scalesQuery ---

test('scalesQuery("C#","blues") → "?root=C%23&scale=blues"', () => {
  assert.equal(scalesQuery("C#", "blues"), "?root=C%23&scale=blues");
});

test('scalesQuery("A","minor_pentatonic") → "?root=A&scale=minor_pentatonic"', () => {
  assert.equal(scalesQuery("A", "minor_pentatonic"), "?root=A&scale=minor_pentatonic");
});

test('scalesQuery("F#","major") → "?root=F%23&scale=major"', () => {
  assert.equal(scalesQuery("F#", "major"), "?root=F%23&scale=major");
});
