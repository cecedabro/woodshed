// Turns jittery pitch readings into steady notes, pure. See docs/frontend.md §listen.
import { noteFor } from "./pitch.js";

export const STABLE = 3;   // readings of the same MIDI before a note is "on"
export const SILENT = 2;   // nulls in a row before an "on" note goes "off"

/** Returns {push(freq | null, a4 = 440) -> event | null} (L24). Rules: docs/frontend.md §listen. */
export function createNoteTracker() {
  let pendingMidi = null;
  let pendingCount = 0;
  let noteOn = false;
  let currentMidi = null;
  let silentCount = 0;

  return {
    push(freq, a4 = 440) {
      if (freq == null) {
        if (noteOn) {
          silentCount++;
          if (silentCount >= SILENT) {
            noteOn = false;
            currentMidi = null;
            silentCount = 0;
            return { type: "off" };
          }
        } else {
          pendingMidi = null;
          pendingCount = 0;
        }
        return null;
      }

      const note = noteFor(freq, a4);
      const midi = note.midi;
      silentCount = 0; // only nulls in a row count as silence

      if (noteOn) {
        if (midi === currentMidi) {
          return null;
        }
        if (midi === pendingMidi) {
          pendingCount++;
          if (pendingCount >= STABLE) {
            currentMidi = midi;
            pendingCount = 0;
            return { type: "on", midi, name: note.name, octave: note.octave };
          }
        } else {
          pendingMidi = midi;
          pendingCount = 1;
        }
        return null;
      }

      // Not on a note yet
      if (midi === pendingMidi) {
        pendingCount++;
        if (pendingCount >= STABLE) {
          noteOn = true;
          currentMidi = midi;
          pendingCount = 0;
          return { type: "on", midi, name: note.name, octave: note.octave };
        }
      } else {
        pendingMidi = midi;
        pendingCount = 1;
      }
      return null;
    }
  };
}
