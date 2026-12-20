// Fretboard maths, pure. See docs/frontend.md §theory (geometry is specified there).
import { TUNING, inScale, degreeOf, midiName, rootIndex } from "./theory.js";

/**
 * Every place a scale note can be played (L01).
 * Steps: 1. for string s = 0..5 and fret f = 0..maxFret: midi = TUNING[s] + f.
 * 2. keep it when inScale(midi, root, scaleId).
 * 3. push {string: s, fret: f, midi, note: midiName(midi).name, degree: degreeOf(...), isRoot: degree === 1}.
 * Order: by string, then fret. Unknown scale -> [].
 */
export function fretPositions(root, scaleId, maxFret = 15) {
  const result = [];
  for (let s = 0; s < 6; s++) {
    for (let f = 0; f <= maxFret; f++) {
      const midi = TUNING[s] + f;
      if (!inScale(midi, root, scaleId)) continue;
      const deg = degreeOf(midi, root, scaleId);
      if (deg === null) continue;
      result.push({ string: s, fret: f, midi, note: midiName(midi).name, degree: deg, isRoot: deg === 1 });
    }
  }
  return result;
}

/**
 * Where one MIDI note can be played (L02): [{string, fret}] with 0 <= fret <= maxFret, by string.
 */
export function positionsFor(midi, maxFret = 15) {
  const result = [];
  for (let s = 0; s < 6; s++) {
    const fret = midi - TUNING[s];
    if (fret >= 0 && fret <= maxFret) {
      result.push({ string: s, fret });
    }
  }
  return result;
}

export const WIDTH = 720;
export const HEIGHT = 170;
export const NUT_X = 30;

/** x of the centre of a dot at fret f: 15 for f = 0, else NUT_X + (f - 0.5) * fw. */
export function fretX(fret, maxFret) {
  const fw = (WIDTH - 40) / maxFret;
  return fret === 0 ? 15 : NUT_X + (fret - 0.5) * fw;
}

/** y of string s (0 = low E at the bottom): 20 + (5 - s) * 26. */
export function stringY(string) {
  return 20 + (5 - string) * 26;
}

/**
 * The drawing as plain shapes (L03 strings + frets, L04 inlays, L05 dots).
 * Returns {width: WIDTH, height: HEIGHT, shapes: [...]} with shapes in this order:
 * strings (L03), frets (L03), inlays (L04), dots (L05). Shape formats: docs/frontend.md §theory.
 */
export function fretboardModel(positions, maxFret = 15, labels = "note") {
  const fw = (WIDTH - 40) / maxFret;
  const shapes = [];

  // strings (L03)
  for (let s = 0; s < 6; s++) {
    shapes.push({
      kind: "string",
      x1: NUT_X,
      y1: stringY(s),
      x2: 710,
      y2: stringY(s),
      cls: "fb-string",
    });
  }

  // frets (L03)
  for (let k = 0; k <= maxFret; k++) {
    const x = NUT_X + k * fw;
    const cls = k === 0 ? "fb-fret fb-nut" : "fb-fret";
    shapes.push({
      kind: "fret",
      x1: x,
      y1: 20,
      x2: x,
      y2: 150,
      cls,
    });
  }

  // inlays (L04)
  const inlayFrets = [3, 5, 7, 9, 15];
  for (const f of inlayFrets) {
    if (f > maxFret) continue;
    shapes.push({ kind: "inlay", cx: fretX(f, maxFret), cy: 85, r: 4, cls: "fb-inlay" });
  }
  if (12 <= maxFret) {
    shapes.push({ kind: "inlay", cx: fretX(12, maxFret), cy: 59, r: 4, cls: "fb-inlay" });
    shapes.push({ kind: "inlay", cx: fretX(12, maxFret), cy: 111, r: 4, cls: "fb-inlay" });
  }

  // dots (L05)
  for (const p of positions) {
    const cls = p.isRoot ? "fb-dot is-root" : "fb-dot";
    let label = "";
    if (labels === "note") {
      label = p.isRoot ? p.note : "";
    } else if (labels === "degree") {
      label = String(p.degree);
    }
    shapes.push({ kind: "dot", cx: fretX(p.fret, maxFret), cy: stringY(p.string), r: 10, cls, label, midi: p.midi });
  }

  return { width: WIDTH, height: HEIGHT, shapes };
}
