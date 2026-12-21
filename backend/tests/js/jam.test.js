import { test } from "node:test";
import assert from "node:assert/strict";
import { JamPlayer } from "../../app/static/js/jam.js";
import { jamPlan } from "../../app/static/js/jam-schedule.js";

function param(v = 0) {
  return {
    value: v,
    events: [],
    setValueAtTime(x, t) { this.events.push(["set", x, t]); },
    linearRampToValueAtTime(x, t) { this.events.push(["lin", x, t]); },
    exponentialRampToValueAtTime(x, t) { this.events.push(["exp", x, t]); },
  };
}

function node(kind) {
  return { kind, connect() {}, disconnect() { this.disconnected = true; } };
}

function fakeCtx() {
  const calls = { osc: [], src: [], filter: [], gain: [] };
  const ctx = {
    calls,
    currentTime: 0,
    sampleRate: 48000,
    destination: node("dest"),
    createOscillator() {
      const o = { ...node("osc"), type: "", frequency: param(), start(t) { this.at = t; }, stop() {} };
      calls.osc.push(o);
      return o;
    },
    createBufferSource() {
      const s = { ...node("src"), buffer: null, start(t) { this.at = t; }, stop() {} };
      calls.src.push(s);
      return s;
    },
    createBiquadFilter() {
      const f = { ...node("filter"), type: "", frequency: param() };
      calls.filter.push(f);
      return f;
    },
    createGain() {
      const g = { ...node("gain"), gain: param(1) };
      calls.gain.push(g);
      return g;
    },
    createBuffer(ch, n) {
      const data = new Float32Array(n);
      return { getChannelData: () => data };
    },
  };
  return ctx;
}

function fakeTimers() {
  const t = { cb: null, cleared: false };
  t.setInterval = (cb) => { t.cb = cb; return 1; };
  t.clearInterval = () => { t.cleared = true; t.cb = null; };
  t.tick = () => t.cb && t.cb();
  return t;
}

const plan = (bpm = 120, style = "rock") =>
  jamPlan({ key: "A", progression: "blues12", style, bpm }, 0);

test("start schedules oscillators and noise after the first tick", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  p.start(plan());
  assert.equal(ctx.calls.osc.length, 0);
  timers.tick();
  assert.ok(ctx.calls.osc.length > 0);
  assert.ok(ctx.calls.src.length > 0);
});

test("a second tick without time passing schedules nothing new", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  p.start(plan());
  timers.tick();
  const n = ctx.calls.osc.length + ctx.calls.src.length;
  timers.tick();
  assert.equal(ctx.calls.osc.length + ctx.calls.src.length, n);
});

test("stop clears the interval and silences the bus", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  p.start(plan());
  timers.tick();
  p.stop();
  assert.ok(timers.cleared);
  assert.equal(p.playing, false);
  const n = ctx.calls.osc.length;
  ctx.currentTime = 1;
  timers.tick();
  assert.equal(ctx.calls.osc.length, n);
});

test("onBar reports each bar once with its chord", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  const bars = [];
  p.onBar((b) => bars.push(b));
  p.start(plan(120));
  timers.tick();
  assert.equal(bars.length, 1);
  assert.equal(bars[0].barCount, 0);
  assert.equal(bars[0].bar, 0);
  assert.equal(bars[0].chord.name, "A7");
  ctx.currentTime = 1.95; // one bar at 120 bpm is 2 s
  timers.tick();
  timers.tick();
  assert.equal(bars.length, 2);
  assert.equal(bars[1].barCount, 1);
});

test("setPlan takes effect from the next bar", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  const bars = [];
  p.onBar((b) => bars.push(b));
  p.start(plan(120));
  timers.tick();
  ctx.currentTime = 0.5;
  p.setPlan(plan(60, "rock"));
  timers.tick();
  assert.equal(bars.length, 1, "no new bar before the boundary");
  const kicksBefore = ctx.calls.osc.filter((o) => o.type === "sine").length;
  ctx.currentTime = 1.95;
  timers.tick();
  assert.equal(bars.length, 2);
  assert.equal(bars[1].barCount, 0, "the new plan counts from 0");
  assert.equal(bars[1].time, 2000, "it starts at the old plan's next bar");
  // at 60 bpm the next kick is at beat 2 = 2 s later (4000 ms), not 1 s later as at 120 bpm
  ctx.currentTime = 2.95;
  timers.tick();
  const kicks = ctx.calls.osc.filter((o) => o.type === "sine").map((o) => o.at);
  assert.equal(kicks.length, kicksBefore + 1);
  ctx.currentTime = 3.95;
  timers.tick();
  const later = ctx.calls.osc.filter((o) => o.type === "sine").map((o) => o.at);
  assert.equal(later[later.length - 1], 4);
});

test("setVolume sets the master gain, clamped", () => {
  const ctx = fakeCtx();
  const p = new JamPlayer(ctx, fakeTimers());
  const master = ctx.calls.gain[0];
  p.setVolume(0.25);
  assert.equal(master.gain.value, 0.25);
  p.setVolume(3);
  assert.equal(master.gain.value, 1);
});

test("bass plays at the right frequency", () => {
  const ctx = fakeCtx();
  const timers = fakeTimers();
  const p = new JamPlayer(ctx, timers);
  p.start(plan());
  timers.tick();
  const bass = ctx.calls.osc.find((o) => o.type === "triangle");
  assert.ok(bass);
  assert.ok(Math.abs(bass.frequency.events[0][1] - 55) < 1e-6, "A1 = 55 Hz");
});
