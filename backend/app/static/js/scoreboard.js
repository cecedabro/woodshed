// In-scale score for /listen, pure. See docs/frontend.md §listen.
import { inScale } from "./theory.js";

/** Returns {add(midi) -> {inScale}, summary(), reset()} (L25). */
export function createScoreboard(root, scaleId) {
  throw new Error("not implemented: L25");
}

/** "In scale: N of M (P %)" (L26). */
export function scoreText(summary) {
  throw new Error("not implemented: L26");
}

/** "In the scale (degree 3)" / "In the scale" when degree is null / "Outside the scale" (L26). */
export function statusText(isInScale, degree) {
  throw new Error("not implemented: L26");
}
