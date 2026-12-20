// Tests for progressions.js — chord progressions and chord tones.
// Run with: cd backend && node --test tests/js/progressions.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { PROGRESSIONS, chordTones } from "../../app/static/js/progressions.js";
import { SCALES } from "../../app/static/js/theory.js";

// --- PROGRESSIONS: count and ids ---

test("PROGRESSIONS.length is 7", () => {
  assert.equal(PROGRESSIONS.length, 7);
});

test("PROGRESSIONS ids are blues12 minor_blues minor_vamp rock_145 minor_rock mixo_vamp one_chord", () => {
  const expected = ["blues12", "minor_blues", "minor_vamp", "rock_145", "minor_rock", "mixo_vamp", "one_chord"];
  assert.equal(PROGRESSIONS.length, expected.length);
  PROGRESSIONS.forEach((p, i) => {
    assert.equal(p.id, expected[i], `PROGRESSIONS[${i}].id`);
  });
});

// --- PROGRESSIONS: every scale is a valid id in SCALES ---

test("every PROGRESSIONS scale is a valid id in SCALES", () => {
  const scaleIds = SCALES.map((s) => s.id);
  PROGRESSIONS.forEach((p) => {
    assert.ok(scaleIds.includes(p.scale), `${p.id}.scale "${p.scale}" not in SCALES`);
  });
});

// --- chordTones ---

test('chordTones(9,"7") deepEquals [9,1,4,7]', () => {
  assert.deepEqual(chordTones(9, "7"), [9, 1, 4, 7]);
});

test('chordTones(9,"m") deepEquals [9,0,4]', () => {
  assert.deepEqual(chordTones(9, "m"), [9, 0, 4]);
});

test('chordTones(0,"m7") deepEquals [0,3,7,10]', () => {
  assert.deepEqual(chordTones(0, "m7"), [0, 3, 7, 10]);
});

test('chordTones(11,"") deepEquals [11,3,6]', () => {
  assert.deepEqual(chordTones(11, ""), [11, 3, 6]);
});
