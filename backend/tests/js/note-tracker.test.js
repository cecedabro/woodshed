import { describe, it, test } from "node:test";
import assert from "node:assert/strict";
import { createNoteTracker } from "../../app/static/js/note-tracker.js";

describe("createNoteTracker", () => {
  it("three readings of 110 Hz give null, null, then on A2", () => {
    const t = createNoteTracker();
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(110), null);
    const third = t.push(110);
    assert.deepStrictEqual(third, { type: "on", midi: 45, name: "A", octave: 2 });
  });

  it("a fourth 110 after on gives null", () => {
    const t = createNoteTracker();
    t.push(110);
    t.push(110);
    t.push(110); // on
    assert.strictEqual(t.push(110), null);
  });

  it("110,110,82.41,110,110,110: five nulls, then on A2 (no off)", () => {
    const t = createNoteTracker();
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(82.41), null);
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(110), null);
    const sixth = t.push(110);
    assert.deepStrictEqual(sixth, { type: "on", midi: 45, name: "A", octave: 2 });
  });

  it("after on, one null gives null, two nulls give off", () => {
    const t = createNoteTracker();
    t.push(110);
    t.push(110);
    t.push(110); // on A2
    assert.strictEqual(t.push(null), null);
    const off = t.push(null);
    assert.deepStrictEqual(off, { type: "off" });
  });

  it("after A2 is on, 82.41×3 gives null,null,on E2 without off", () => {
    const t = createNoteTracker();
    t.push(110);
    t.push(110);
    t.push(110); // on A2
    assert.strictEqual(t.push(82.41), null);
    assert.strictEqual(t.push(82.41), null);
    const third = t.push(82.41);
    assert.deepStrictEqual(third, { type: "on", midi: 40, name: "E", octave: 2 });
  });

  it("110,110,null,110,110: all null (null resets pending)", () => {
    const t = createNoteTracker();
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(null), null);
    assert.strictEqual(t.push(110), null);
    assert.strictEqual(t.push(110), null);
  });

  it("440,446,440: same MIDI A4, on on third", () => {
    const t = createNoteTracker();
    assert.strictEqual(t.push(440), null);
    assert.strictEqual(t.push(446), null);
    const third = t.push(440);
    assert.deepStrictEqual(third, { type: "on", midi: 69, name: "A", octave: 4 });
  });

  it("push(432,432) three times gives on A4 (midi 69)", () => {
    const t = createNoteTracker();
    assert.strictEqual(t.push(432, 432), null);
    assert.strictEqual(t.push(432, 432), null);
    const third = t.push(432, 432);
    assert.deepStrictEqual(third, { type: "on", midi: 69, name: "A", octave: 4 });
  });
});

test("single dropouts between readings of the same note do not end it", () => {
  const t = createNoteTracker();
  const a = 440;
  t.push(a); t.push(a);
  assert.equal(t.push(a).type, "on");
  assert.equal(t.push(null), null);
  assert.equal(t.push(a), null);
  assert.equal(t.push(null), null, "one null after a reading is not silence yet");
  assert.equal(t.push(null).type, "off");
});
