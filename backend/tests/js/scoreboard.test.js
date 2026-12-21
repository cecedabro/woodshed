import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { createScoreboard, scoreText, statusText } from "../../app/static/js/scoreboard.js";

describe("createScoreboard", () => {
  it("new board summary is {total:0,inScale:0,outside:0,percent:0}", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    assert.deepStrictEqual(board.summary(), { total: 0, inScale: 0, outside: 0, percent: 0 });
  });

  it("A minor pentatonic: add(69)→{inScale:true}, add(70)→{inScale:false}, add(57)→{inScale:true}", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    assert.deepStrictEqual(board.add(69), { inScale: true });
    assert.deepStrictEqual(board.add(70), { inScale: false });
    assert.deepStrictEqual(board.add(57), { inScale: true });
  });

  it("after adds above, summary is {total:3,inScale:2,outside:1,percent:67}", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    board.add(69);
    board.add(70);
    board.add(57);
    assert.deepStrictEqual(board.summary(), { total: 3, inScale: 2, outside: 1, percent: 67 });
  });

  it("1 of 3 → 33%", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    board.add(70);
    board.add(71);
    board.add(81);
    assert.deepStrictEqual(board.summary(), { total: 3, inScale: 1, outside: 2, percent: 33 });
  });

  it("3 of 3 → 100%", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    board.add(69);
    board.add(57);
    board.add(52);
    assert.deepStrictEqual(board.summary(), { total: 3, inScale: 3, outside: 0, percent: 100 });
  });

  it("reset() zeroes everything", () => {
    const board = createScoreboard("A", "minor_pentatonic");
    board.add(69);
    board.add(70);
    board.reset();
    assert.deepStrictEqual(board.summary(), { total: 0, inScale: 0, outside: 0, percent: 0 });
  });

  it("unknown scale counts everything as outside", () => {
    const board = createScoreboard("A", "nope");
    assert.deepStrictEqual(board.add(69), { inScale: false });
    assert.deepStrictEqual(board.summary(), { total: 1, inScale: 0, outside: 1, percent: 0 });
  });
});

describe("scoreText", () => {
  it("empty board → \"In scale: 0 of 0 (0 %)\"", () => {
    assert.strictEqual(scoreText({ total: 0, inScale: 0, outside: 0, percent: 0 }), "In scale: 0 of 0 (0 %)");
  });

  it("{total:3,inScale:2,outside:1,percent:67} → \"In scale: 2 of 3 (67 %)\"", () => {
    assert.strictEqual(scoreText({ total: 3, inScale: 2, outside: 1, percent: 67 }), "In scale: 2 of 3 (67 %)");
  });

  it("3 of 3 → 100%", () => {
    assert.strictEqual(scoreText({ total: 3, inScale: 3, outside: 0, percent: 100 }), "In scale: 3 of 3 (100 %)");
  });
});

describe("statusText", () => {
  it("true, 3 → \"In the scale (degree 3)\"", () => {
    assert.strictEqual(statusText(true, 3), "In the scale (degree 3)");
  });

  it("true, null → \"In the scale\"", () => {
    assert.strictEqual(statusText(true, null), "In the scale");
  });

  it("false, null → \"Outside the scale\"", () => {
    assert.strictEqual(statusText(false, null), "Outside the scale");
  });
});
