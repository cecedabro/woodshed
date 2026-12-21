// JamPlayer: plays a jam plan with Web Audio (docs/frontend.md §jam).
// Look-ahead like Metronome: every 25 ms schedule the events of the next 100 ms.
import { jamEvents } from "./jam-schedule.js";

const LOOK_AHEAD_MS = 100;
const TICK_MS = 25;

const freqOf = (midi) => 440 * 2 ** ((midi - 69) / 12);

export class JamPlayer {
  /**
   * @param {AudioContext} ctx
   * @param {{setInterval?: Function, clearInterval?: Function}} [timers] injectable for tests
   */
  constructor(ctx, timers = {}) {
    this._ctx = ctx;
    this._setInterval = timers.setInterval ?? globalThis.setInterval.bind(globalThis);
    this._clearInterval = timers.clearInterval ?? globalThis.clearInterval.bind(globalThis);
    this._master = ctx.createGain();
    this._master.gain.value = 0.7;
    this._master.connect(ctx.destination);
    this._bus = null;
    this._noise = null;
    this._timer = null;
    this._plan = null;
    this._pending = null;
    this._from = 0;
    this._lastBar = -1;
    this._onBar = null;
  }

  onBar(cb) {
    this._onBar = cb;
  }

  get playing() {
    return this._timer !== null;
  }

  /** Start playing `plan` ({startTime (ms, context time), bpm, style, chords}). */
  start(plan) {
    this.stop();
    this._plan = plan;
    this._pending = null;
    this._from = plan.startTime;
    this._lastBar = -1;
    this._bus = this._ctx.createGain();
    this._bus.connect(this._master);
    this._timer = this._setInterval(() => this._tick(), TICK_MS);
  }

  /** Stop and silence what was already queued. */
  stop() {
    if (this._timer !== null) {
      this._clearInterval(this._timer);
      this._timer = null;
    }
    if (this._bus) {
      this._bus.disconnect();
      this._bus = null;
    }
  }

  /** Switch to a new plan from the next bar on (its startTime is ignored). */
  setPlan(plan) {
    if (!this.playing) {
      this._plan = plan;
      return;
    }
    this._pending = plan;
  }

  setVolume(v) {
    this._master.gain.value = Math.max(0, Math.min(1, Number(v) || 0));
  }

  _barMs(plan) {
    return (4 * 60000) / plan.bpm;
  }

  _tick() {
    if (!this.playing) return;
    const now = this._ctx.currentTime * 1000;
    const until = Math.max(now + LOOK_AHEAD_MS, this._from);
    let from = this._from;
    if (this._pending) {
      const barMs = this._barMs(this._plan);
      const bars = Math.ceil((from - this._plan.startTime) / barMs - 1e-9);
      const boundary = this._plan.startTime + Math.max(0, bars) * barMs;
      if (boundary < until) {
        this._schedule(jamEvents(this._plan, from, boundary), now);
        this._plan = { ...this._pending, startTime: boundary };
        this._pending = null;
        this._lastBar = -1;
        from = boundary;
      }
    }
    this._schedule(jamEvents(this._plan, from, until), now);
    this._from = until;
  }

  _schedule(events, now) {
    for (const e of events) {
      if (e.beat === 0 && e.barCount !== this._lastBar) {
        this._lastBar = e.barCount;
        if (this._onBar) this._onBar({ barCount: e.barCount, bar: e.bar, chord: e.chord, time: e.time });
      }
      if (e.time < now - 20) continue; // too late to play
      this._voice(e, e.time / 1000);
    }
  }

  _noiseBuffer() {
    if (!this._noise) {
      const rate = this._ctx.sampleRate;
      this._noise = this._ctx.createBuffer(1, rate, rate);
      const data = this._noise.getChannelData(0);
      for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this._noise;
  }

  _envelope(peak, when, length) {
    const g = this._ctx.createGain();
    g.gain.setValueAtTime(peak, when);
    g.gain.linearRampToValueAtTime(0, when + length);
    g.connect(this._bus);
    return g;
  }

  _noiseHit(when, length, filterType, freq, peak) {
    const src = this._ctx.createBufferSource();
    src.buffer = this._noiseBuffer();
    const filter = this._ctx.createBiquadFilter();
    filter.type = filterType;
    filter.frequency.value = freq;
    src.connect(filter);
    filter.connect(this._envelope(peak, when, length));
    src.start(when);
    src.stop(when + length);
  }

  _tone(type, midi, when, length, peak, through) {
    const osc = this._ctx.createOscillator();
    osc.type = type;
    osc.frequency.setValueAtTime(freqOf(midi), when);
    const env = this._envelope(peak, when, length);
    if (through) {
      osc.connect(through);
      through.connect(env);
    } else {
      osc.connect(env);
    }
    osc.start(when);
    osc.stop(when + length);
  }

  _voice(e, when) {
    const ctx = this._ctx;
    switch (e.voice) {
      case "kick": {
        const osc = ctx.createOscillator();
        osc.type = "sine";
        osc.frequency.setValueAtTime(150, when);
        osc.frequency.exponentialRampToValueAtTime(50, when + 0.08);
        osc.connect(this._envelope(1, when, 0.15));
        osc.start(when);
        osc.stop(when + 0.15);
        break;
      }
      case "snare":
        this._noiseHit(when, 0.12, "bandpass", 1800, 0.8);
        break;
      case "hat":
        this._noiseHit(when, 0.04, "highpass", 7000, 0.3);
        break;
      case "bass":
        this._tone("triangle", e.midi, when, e.dur, 0.6);
        break;
      case "comp":
        for (const midi of e.midis) {
          const filter = ctx.createBiquadFilter();
          filter.type = "lowpass";
          filter.frequency.value = 1200;
          this._tone("sawtooth", midi, when, e.dur, 0.12, filter);
        }
        break;
    }
  }
}
