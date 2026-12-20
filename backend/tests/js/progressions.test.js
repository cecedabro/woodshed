// Tests for progressions.js — chord progressions and chord tones.
// Run with: cd backend && node --test tests/js/progressions.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { PROGRESSIONS, chordTones, chordsFor, scaleLink } from "../../app/static/js/progressions.js";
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

// --- chordsFor ---

test('chordsFor("blues12","A") maps to ["A7","A7","A7","A7","D7","D7","A7","A7","E7","D7","A7","E7"]', () => {
  const result = chordsFor("blues12", "A").map((c) => c.name);
  assert.deepEqual(result, ["A7", "A7", "A7", "A7", "D7", "D7", "A7", "A7", "E7", "D7", "A7", "E7"]);
});

test('chordsFor("minor_rock","E") maps to ["Em","D","C","D"]', () => {
  const result = chordsFor("minor_rock", "E").map((c) => c.name);
  assert.deepEqual(result, ["Em", "D", "C", "D"]);
});

test('chordsFor("minor_vamp","A") maps to ["Am7","Am7","D7","D7"]', () => {
  const result = chordsFor("minor_vamp", "A").map((c) => c.name);
  assert.deepEqual(result, ["Am7", "Am7", "D7", "D7"]);
});

test('chordsFor("rock_145","G")[0] deepEquals {bar:0, pc:7, root:"G", quality:"", name:"G"}', () => {
  const result = chordsFor("rock_145", "G")[0];
  assert.deepEqual(result, { bar: 0, pc: 7, root: "G", quality: "", name: "G" });
});

test('chordsFor("nonexistent","C") returns []', () => {
  assert.deepEqual(chordsFor("nonexistent", "C"), []);
});

// --- scaleLink ---

test('scaleLink("blues12","A","scales") is "/scales?root=A&scale=blues"', () => {
  assert.equal(scaleLink("blues12", "A", "scales"), "/scales?root=A&scale=blues");
});

test('scaleLink("minor_rock","C#","listen") is "/listen?root=C%23&scale=minor_pentatonic"', () => {
  assert.equal(scaleLink("minor_rock", "C#", "listen"), "/listen?root=C%23&scale=minor_pentatonic");
});

test('scaleLink("mixo_vamp","G","scales") ends with "scale=mixolydian"', () => {
  const result = scaleLink("mixo_vamp", "G", "scales");
  assert.ok(result.endsWith("scale=mixolydian"), `${result} does not end with scale=mixolydian`);
});

test('scaleLink("nonexistent","C","scales") is "/scales"', () => {
  assert.equal(scaleLink("nonexistent", "C", "scales"), "/scales");
});

test('scaleLink("blues12","A","other") starts with "/scales?"', () => {
  const result = scaleLink("blues12", "A", "other");
  assert.ok(result.startsWith("/scales?"), `${result} does not start with /scales?`);
});
