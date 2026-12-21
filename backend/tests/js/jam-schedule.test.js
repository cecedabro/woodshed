// Tests for jam-schedule.js — jamEvents (L12).
// Run with: cd backend && node --test tests/js/jam-schedule.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { jamEvents, jamPlan } from "../../app/static/js/jam-schedule.js";
import { chordsFor } from "../../app/static/js/progressions.js";

const plan = { startTime: 10_000, bpm: 120, style: "rock", chords: chordsFor("blues12", "A") };

test("[10000,11000) has 9 events (1 kick, 1 snare, 4 hats, 2 bass, 1 comp)", () => {
  const events = jamEvents(plan, 10000, 11000);
  assert.equal(events.length, 9);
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
  assert.equal(kick, 1);
  assert.equal(snare, 1);
  assert.equal(hat, 4);
  assert.equal(bass, 2);
  assert.equal(comp, 1);
});

test("snare time is 10500", () => {
  const events = jamEvents(plan, 10000, 11000);
  const snares = events.filter((e) => e.voice === "snare");
  assert.equal(snares.length, 1);
  assert.equal(snares[0].time, 10500);
});

test("hat times are 10000, 10250, 10500, 10750", () => {
  const events = jamEvents(plan, 10000, 11000);
  const hats = events.filter((e) => e.voice === "hat");
  assert.equal(hats.length, 4);
  const times = hats.map((e) => e.time);
  assert.deepEqual(times, [10000, 10250, 10500, 10750]);
});

test("comp has dur 0.95 and midis [57,61,64,67]", () => {
  const events = jamEvents(plan, 10000, 11000);
  const comps = events.filter((e) => e.voice === "comp");
  assert.equal(comps.length, 1);
  assert.equal(comps[0].dur, 0.95);
  assert.deepEqual(comps[0].midis, [57, 61, 64, 67]);
});

test("every event has barCount 0, bar 0 and chord.name A7", () => {
  const events = jamEvents(plan, 10000, 11000);
  for (const e of events) {
    assert.equal(e.barCount, 0);
    assert.equal(e.bar, 0);
    assert.equal(e.chord.name, "A7");
  }
});

test("[10000,10000) is []", () => {
  const events = jamEvents(plan, 10000, 10000);
  assert.deepEqual(events, []);
});

test("chords: [] gives []", () => {
  const emptyPlan = { ...plan, chords: [] };
  const events = jamEvents(emptyPlan, 10000, 11000);
  assert.deepEqual(events, []);
});

test("events are sorted by time", () => {
  const events = jamEvents(plan, 10000, 11000);
  for (let i = 1; i < events.length; i++) {
    assert.ok(events[i].time >= events[i - 1].time, `events not sorted at index ${i}: ${events[i - 1].time} > ${events[i].time}`);
  }
});

// L13 tests
test("[12000,14000) has 18 events, all barCount 1 and bar 1", () => {
  const events = jamEvents(plan, 12000, 14000);
  assert.equal(events.length, 18);
  for (const e of events) {
    assert.equal(e.barCount, 1);
    assert.equal(e.bar, 1);
  }
});

test("bar 12 (fromMs=34000) has bar 0, barCount 12, chord.name A7", () => {
  const events = jamEvents(plan, 34000, 36000);
  assert.ok(events.length > 0);
  for (const e of events) {
    assert.equal(e.barCount, 12);
    assert.equal(e.bar, 0);
    assert.equal(e.chord.name, "A7");
  }
});

test("[13000,15000) contains events of bars 1 and 2", () => {
  const events = jamEvents(plan, 13000, 15000);
  const bars = new Set(events.map((e) => e.bar));
  assert.ok(bars.has(1));
  assert.ok(bars.has(2));
  assert.equal(bars.size, 2);
});

test("[10000,12345) + [12345,20000) equals [10000,20000)", () => {
  const a = jamEvents(plan, 10000, 12345);
  const b = jamEvents(plan, 12345, 20000);
  const combined = [...a, ...b];
  const full = jamEvents(plan, 10000, 20000);
  assert.equal(combined.length, full.length);
  // Check same times and voices, none twice
  for (let i = 0; i < combined.length; i++) {
    assert.equal(combined[i].time, full[i].time);
    assert.equal(combined[i].voice, full[i].voice);
  }
});

test("bpm: 60, snare of bar 0 at 11000", () => {
  const plan60 = { ...plan, bpm: 60 };
  const events = jamEvents(plan60, 10000, 11500);
  const snares = events.filter((e) => e.voice === "snare");
  assert.equal(snares.length, 1);
  assert.equal(snares[0].time, 11000);
});

test("[0,10000) is []", () => {
  const events = jamEvents(plan, 0, 10000);
  assert.deepEqual(events, []);
});

// L14 tests
test("jamPlan basics: startTime 5000, bpm 100, style rock, 12 chords, first named A7", () => {
  const result = jamPlan({ key: "A", progression: "blues12", style: "rock", bpm: 100 }, 5000);
  assert.equal(result.startTime, 5000);
  assert.equal(result.bpm, 100);
  assert.equal(result.style, "rock");
  assert.equal(result.chords.length, 12);
  assert.equal(result.chords[0].name, "A7");
});

test("jamPlan key E with minor_rock gives chords Em D C D", () => {
  const result = jamPlan({ key: "E", progression: "minor_rock", style: "rock", bpm: 80 }, 0);
  assert.equal(result.chords.length, 4);
  assert.equal(result.chords[0].name, "Em");
  assert.equal(result.chords[1].name, "D");
  assert.equal(result.chords[2].name, "C");
  assert.equal(result.chords[3].name, "D");
});

test("jamPlan unknown progression gives chords: []", () => {
  const result = jamPlan({ key: "A", progression: "nonexistent", style: "rock", bpm: 100 }, 5000);
  assert.deepEqual(result.chords, []);
});
