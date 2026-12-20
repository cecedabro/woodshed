// Drum, bass and chord patterns for one bar, pure. See docs/frontend.md §jam.
import { QUALITIES } from "./progressions.js";

export const STYLES = ["shuffle", "rock"];
export const VOICE_ORDER = ["kick", "snare", "hat", "bass", "comp"];

/** Lowest MIDI >= 28 (E1) with pitch class pc, plus step (L09). (9, 0) -> 33; (4, 0) -> 28. */
export function bassMidi(pc, step) {
  const base = 28 + (pc - (28 % 12) + 12) % 12;
  return base + step;
}

/** [48 + chord.pc + offset for each offset in QUALITIES[chord.quality]] (L09). A7 -> [57, 61, 64, 67]. */
export function voicing(chord) {
  const offsets = QUALITIES[chord.quality];
  if (!offsets) return [];
  return offsets.map((o) => 48 + chord.pc + o);
}

/**
 * Events of one 4-beat bar (L10 rock, L11 shuffle): [{beat, voice, midi?, midis?, dur}].
 * Sort by beat, then by VOICE_ORDER. Unknown style -> rock. Patterns: docs/frontend.md §jam.
 */
export function barEvents(style, chord) {
  const s = style === "shuffle" ? "shuffle" : "rock";

  const events = [];

  // drums: kick at 0 and 2
  [0, 2].forEach((beat) => {
    events.push({ beat, voice: "kick", dur: 0.1 });
  });

  // snare at 1 and 3
  [1, 3].forEach((beat) => {
    events.push({ beat, voice: "snare", dur: 0.1 });
  });

  // hat at every half beat: 0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5
  for (let h = 0; h < 4; h += 0.5) {
    events.push({ beat: h, voice: "hat", dur: 0.1 });
  }

  // bass on beats 0, 1, 2, 3 with midi: bassMidi(pc, 0), dur 0.9
  [0, 1, 2, 3].forEach((beat) => {
    events.push({ beat, voice: "bass", midi: bassMidi(chord.pc, 0), dur: 0.9 });
  });

  // comp at 0 and 2, midis: voicing(chord), dur 1.9
  [0, 2].forEach((beat) => {
    events.push({ beat, voice: "comp", midis: voicing(chord), dur: 1.9 });
  });

  // sort by beat, then by VOICE_ORDER
  events.sort((a, b) => {
    if (a.beat !== b.beat) return a.beat - b.beat;
    return VOICE_ORDER.indexOf(a.voice) - VOICE_ORDER.indexOf(b.voice);
  });

  return events;
}
