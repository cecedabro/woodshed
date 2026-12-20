// Turns jittery pitch readings into steady notes, pure. See docs/frontend.md §listen.
import { noteFor } from "./pitch.js";

export const STABLE = 3;   // readings of the same MIDI before a note is "on"
export const SILENT = 2;   // nulls in a row before an "on" note goes "off"

/** Returns {push(freq | null, a4 = 440) -> event | null} (L24). Rules: docs/frontend.md §listen. */
export function createNoteTracker() {
  throw new Error("not implemented: L24");
}
