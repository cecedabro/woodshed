// In-scale score for /listen, pure. See docs/frontend.md §listen.
import { inScale } from "./theory.js";

/** Returns {add(midi) -> {inScale}, summary(), reset()} (L25). */
export function createScoreboard(root, scaleId) {
  let total = 0;
  let inScaleCount = 0;
  return {
    add(midi) {
      total++;
      const isIS = inScale(midi, root, scaleId);
      if (isIS) inScaleCount++;
      return { inScale: isIS };
    },
    summary() {
      const outside = total - inScaleCount;
      const percent = total === 0 ? 0 : Math.round(100 * inScaleCount / total);
      return { total, inScale: inScaleCount, outside, percent };
    },
    reset() {
      total = 0;
      inScaleCount = 0;
    }
  };
}

/** "In scale: N of M (P %)" (L26). */
export function scoreText(summary) {
  return `In scale: ${summary.inScale} of ${summary.total} (${summary.percent} %)`;
}

/** "In the scale (degree 3)" / "In the scale" when degree is null / "Outside the scale" (L26). */
export function statusText(isInScale, degree) {
  if (!isInScale) return "Outside the scale";
  if (degree === null || degree === undefined) return "In the scale";
  return `In the scale (degree ${degree})`;
}
