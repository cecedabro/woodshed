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
  if (!plan.chords || plan.chords.length === 0) return [];

  const beatMs = 60000 / plan.bpm;
  const barMs = 4 * beatMs;
  let barCount = Math.floor((fromMs - plan.startTime) / barMs);
  if (barCount < 0) barCount = 0;

  const result = [];
  for (let bc = barCount; ; bc++) {
    const barStart = plan.startTime + bc * barMs;
    if (barStart >= untilMs) break;

    const chord = plan.chords[bc % plan.chords.length];
    for (const e of barEvents(plan.style, chord)) {
      const time = plan.startTime + (bc * 4 + e.beat) * beatMs;
      if (time >= fromMs && time < untilMs) {
        result.push({ ...e, time, dur: e.dur * beatMs / 1000, barCount: bc, bar: bc % plan.chords.length, chord });
      }
    }
  }

  result.sort((a, b) => a.time - b.time);
  return result;
}

/** {startTime: now, bpm, style, chords: chordsFor(progression, key)} from saved prefs (L14). */
export function jamPlan(prefs, now) {
  return {
    startTime: now,
    bpm: prefs.bpm,
    style: prefs.style,
    chords: chordsFor(prefs.progression, prefs.key),
  };
}
