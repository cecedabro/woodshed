// Turns a jam plan into timed events, pure. See docs/frontend.md §jam.
import { barEvents } from "./groove.js";
import { chordsFor } from "./progressions.js";

/**
 * Events with a time in [fromMs, untilMs) (L12 one bar, L13 many bars and looping).
 * Steps: 1. beatMs = 60000 / plan.bpm; barMs = 4 * beatMs.
 * 2. for barCount from floor((fromMs - startTime) / barMs) (at least 0) while the bar starts before untilMs:
 *    chord = plan.chords[barCount % chords.length]; for each e of barEvents(plan.style, chord):
 *    time = startTime + (barCount * 4 + e.beat) * beatMs; keep it when fromMs <= time < untilMs.
 * 3. each kept event: {...e, time, dur: e.dur * beatMs / 1000, barCount, bar: barCount % chords.length, chord}.
 * 4. sort by time (stable). Empty chords -> [].
 */
export function jamEvents(plan, fromMs, untilMs) {
  throw new Error("not implemented: L12");
}

/** {startTime: now, bpm, style, chords: chordsFor(progression, key)} from saved prefs (L14). */
export function jamPlan(prefs, now) {
  throw new Error("not implemented: L14");
}
