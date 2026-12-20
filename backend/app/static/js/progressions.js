// Chord progressions for jam tracks, pure. See docs/frontend.md §jam.
import { NOTE_NAMES, rootIndex } from "./theory.js";

export const QUALITIES = { "": [0, 4, 7], m: [0, 3, 7], 7: [0, 4, 7, 10], m7: [0, 3, 7, 10] };

export const PROGRESSIONS = [
  { id: "blues12", name: "12-bar blues", scale: "blues",
    bars: [[0, "7"], [0, "7"], [0, "7"], [0, "7"], [5, "7"], [5, "7"], [0, "7"], [0, "7"], [7, "7"], [5, "7"], [0, "7"], [7, "7"]] },
  { id: "minor_blues", name: "Minor blues", scale: "blues",
    bars: [[0, "m7"], [0, "m7"], [0, "m7"], [0, "m7"], [5, "m7"], [5, "m7"], [0, "m7"], [0, "m7"], [7, "7"], [5, "m7"], [0, "m7"], [7, "7"]] },
  { id: "minor_vamp", name: "Minor vamp", scale: "dorian", bars: [[0, "m7"], [0, "m7"], [5, "7"], [5, "7"]] },
  { id: "rock_145", name: "Rock I – IV – V", scale: "major_pentatonic", bars: [[0, ""], [5, ""], [7, ""], [5, ""]] },
  { id: "minor_rock", name: "Minor rock i – ♭VII – ♭VI – ♭VII", scale: "minor_pentatonic", bars: [[0, "m"], [10, ""], [8, ""], [10, ""]] },
  { id: "mixo_vamp", name: "Mixolydian I – ♭VII – IV", scale: "mixolydian", bars: [[0, ""], [10, ""], [5, ""], [0, ""]] },
  { id: "one_chord", name: "One-chord groove", scale: "minor_pentatonic", bars: [[0, "m7"], [0, "m7"], [0, "m7"], [0, "m7"]] },
];

/**
 * Pitch classes of a chord (L06): (pc + each QUALITIES[quality] offset) % 12.
 * (9, "7") -> [9, 1, 4, 7]
 */
export function chordTones(pc, quality) {
  const offsets = QUALITIES[quality];
  if (!offsets) return [];
  return offsets.map((o) => (pc + o) % 12);
}

/**
 * One chord per bar (L07).
 * Steps: 1. find the progression (unknown -> []). 2. key = rootIndex(keyRoot).
 * 3. for bar i with [offset, quality]: pc = (key + offset) % 12, root = NOTE_NAMES[pc],
 *    push {bar: i, pc, root, quality, name: root + quality}.
 */
export function chordsFor(progId, keyRoot) {
  const prog = PROGRESSIONS.find((p) => p.id === progId);
  if (!prog) return [];
  const key = rootIndex(keyRoot);
  if (key < 0) return [];
  return prog.bars.map((bar, i) => {
    const [offset, quality] = bar;
    const pc = (key + offset) % 12;
    const root = NOTE_NAMES[pc];
    return { bar: i, pc, root, quality, name: root + quality };
  });
}

/**
 * Link to the scale to play over a progression (L08).
 * "/" + page + "?root=" + key + "&scale=" + progression.scale, URL-encoded (URLSearchParams);
 * page other than "listen" -> "scales"; unknown progression -> "/scales".
 */
export function scaleLink(progId, keyRoot, page) {
  const prog = PROGRESSIONS.find((p) => p.id === progId);
  const target = page !== "listen" ? "scales" : page;
  if (!prog) {
    return target === "listen" ? "/listen" : "/scales";
  }
  const params = new URLSearchParams();
  params.set("root", keyRoot);
  params.set("scale", prog.scale);
  return `/${target}?${params.toString()}`;
}
