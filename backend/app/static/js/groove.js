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
  throw new Error("not implemented: L10");
}
