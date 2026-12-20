// Tests for groove.js — bassMidi and voicing (L09).
// Run with: cd backend && node --test tests/js/groove.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { bassMidi, voicing, barEvents } from "../../app/static/js/groove.js";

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

// --- barEvents ---

test("barEvents rock: 18 events (2 kick, 2 snare, 8 hat, 4 bass, 2 comp)", () => {
  const chord = { pc: 9, quality: "7" };
  const events = barEvents("rock", chord);
  assert.equal(events.length, 18);
  let kick = 0, snare = 0, hat = 0, bass = 0, comp = 0;
  for (const e of events) {
    switch (e.voice) {
      case "kick": kick++; break;
      case "snare": snare++; break;
      case "hat": hat++; break;
      case "bass": bass++; break;
      case "comp": comp++; break;
    }
  }
  assert.equal(kick, 2);
  assert.equal(snare, 2);
  assert.equal(hat, 8);
  assert.equal(bass, 4);
  assert.equal(comp, 2);
});

test("barEvents rock beat 0 order: kick, hat, bass, comp", () => {
  const chord = { pc: 9, quality: "7" };
  const events = barEvents("rock", chord);
  const beat0 = events.filter((e) => e.beat === 0);
  assert.deepEqual(beat0.map((e) => e.voice), ["kick", "hat", "bass", "comp"]);
});

test("barEvents rock all bass midis are 33", () => {
  const chord = { pc: 9, quality: "7" };
  const events = barEvents("rock", chord);
  const bassEvents = events.filter((e) => e.voice === "bass");
  for (const e of bassEvents) {
    assert.equal(e.midi, 33);
  }
});

test('barEvents rock comp midis are [57,61,64,67]', () => {
  const chord = { pc: 9, quality: "7" };
  const events = barEvents("rock", chord);
  const compEvents = events.filter((e) => e.voice === "comp");
  assert.equal(compEvents.length, 2);
  for (const e of compEvents) {
    assert.deepEqual(e.midis, [57, 61, 64, 67]);
  }
});

test("barEvents unknown style 'swing' deepEquals rock", () => {
  const chord = { pc: 9, quality: "7" };
  const swing = barEvents("swing", chord);
  const rock = barEvents("rock", chord);
  assert.deepEqual(swing, rock);
});
