// Pure music theory module.
// See docs/frontend.md §theory and SPEC §15.

/** Note names using sharps only; index = pitch class (C = 0). */
export const NOTE_NAMES = [
  "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
];

/** Standard guitar tuning as MIDI numbers: E2 A2 D3 G3 B3 E4. String 0 = low E. */
export const TUNING = [40, 45, 50, 55, 59, 64];

/** Available scales: id, display name, semitone steps from the root. */
export const SCALES = [
  { id: "major", name: "Major", steps: [0, 2, 4, 5, 7, 9, 11] },
  { id: "minor", name: "Natural minor", steps: [0, 2, 3, 5, 7, 8, 10] },
  { id: "major_pentatonic", name: "Major pentatonic", steps: [0, 2, 4, 7, 9] },
  { id: "minor_pentatonic", name: "Minor pentatonic", steps: [0, 3, 5, 7, 10] },
  { id: "blues", name: "Blues", steps: [0, 3, 5, 6, 7, 10] },
  { id: "dorian", name: "Dorian", steps: [0, 2, 3, 5, 7, 9, 10] },
  { id: "mixolydian", name: "Mixolydian", steps: [0, 2, 4, 5, 7, 9, 10] },
  { id: "phrygian", name: "Phrygian", steps: [0, 1, 3, 5, 7, 8, 10] },
  { id: "lydian", name: "Lydian", steps: [0, 2, 4, 6, 7, 9, 11] },
  { id: "harmonic_minor", name: "Harmonic minor", steps: [0, 2, 3, 5, 7, 8, 11] },
];

/**
 * Map a note name (string) to its pitch-class index in NOTE_NAMES.
 * Also accepts "H" for B (German convention) → 11.
 *
 * @param {string} name - note name
 * @returns {number} pitch-class index 0-11, or -1 if unknown
 */
export function rootIndex(name) {
  if (name === "H") return 11;
  const idx = NOTE_NAMES.indexOf(name);
  return idx === -1 ? -1 : idx;
}

/**
 * Return the notes (name strings) of a scale starting from `root`.
 *
 * @param {string} root - root note name (e.g. "A")
 * @param {string} scaleId - scale id from SCALES
 * @returns {string[]} array of note name strings, or [] for unknown inputs
 */
export function scaleNotes(root, scaleId) {
  const ri = rootIndex(root);
  if (ri < 0) return [];
  const scale = SCALES.find((s) => s.id === scaleId);
  if (!scale) return [];
  return scale.steps.map((step) => NOTE_NAMES[(ri + step) % 12]);
}

/**
 * Convert a MIDI note number to its note name and octave.
 *
 * @param {number} midi - MIDI note number (0-127)
 * @returns {{name: string, octave: number}}
 */
export function midiName(midi) {
  return {
    name: NOTE_NAMES[((midi % 12) + 12) % 12],
    octave: Math.floor(midi / 12) - 1,
  };
}

/**
 * Check whether the pitch class of a MIDI note is in the given scale.
 *
 * @param {number} midi - MIDI note number
 * @param {string} root - root note name
 * @param {string} scaleId - scale id from SCALES
 * @returns {boolean}
 */
export function inScale(midi, root, scaleId) {
  const notes = scaleNotes(root, scaleId);
  if (notes.length === 0) return false;
  const pc = ((midi % 12) + 12) % 12;
  const rootI = rootIndex(root);
  const scale = SCALES.find((s) => s.id === scaleId);
  if (!scale) return false;
  const interval = ((pc - rootI) % 12 + 12) % 12;
  return scale.steps.includes(interval);
}

/**
 * Return the 1-based position (degree) of a MIDI note within a scale,
 * or null when the pitch class is outside the scale.
 *
 * @param {number} midi - MIDI note number
 * @param {string} root - root note name
 * @param {string} scaleId - scale id from SCALES
 * @returns {number|null}
 */
export function degreeOf(midi, root, scaleId) {
  const notes = scaleNotes(root, scaleId);
  if (notes.length === 0) return null;
  const pc = ((midi % 12) + 12) % 12;
  const rootI = rootIndex(root);
  const scale = SCALES.find((s) => s.id === scaleId);
  if (!scale) return null;
  const interval = ((pc - rootI) % 12 + 12) % 12;
  const idx = scale.steps.indexOf(interval);
  return idx === -1 ? null : idx + 1;
}

/**
 * Build a human-readable summary string for a scale.
 *
 * @param {string} root - root note name
 * @param {string} scaleId - scale id from SCALES
 * @returns {string} e.g. "A minor pentatonic: A C D E G"
 */
export function scaleSummary(root, scaleId) {
  const notes = scaleNotes(root, scaleId);
  if (notes.length === 0) return "";
  const scale = SCALES.find((s) => s.id === scaleId);
  if (!scale) return "";
  const display = scale.name.toLowerCase();
  return `${root} ${display}: ${notes.join(" ")}`;
}

/**
 * Query string for /scales and /listen (L27).
 * Steps: 1. new URLSearchParams with root then scale. 2. return "?" + params.toString().
 * ("C#", "blues") -> "?root=C%23&scale=blues"
 */
export function scalesQuery(root, scaleId) {
  const params = new URLSearchParams();
  params.set("root", root);
  params.set("scale", scaleId);
  return "?" + params.toString();
}
