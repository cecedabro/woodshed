// Remembered jam settings, pure (storage is passed in). See SPEC 16.4.
import { NOTE_NAMES } from "./theory.js";
import { PROGRESSIONS } from "./progressions.js";
import { STYLES } from "./groove.js";

export const KEY = "woodshed_jam";
export const DEFAULTS = { key: "A", progression: "blues12", style: "shuffle", bpm: 90, volume: 0.7 };

/** Clamp n to [lo, hi], round to integer. */
function clampRound(n, lo, hi) {
  return Math.min(hi, Math.max(lo, Math.round(n)));
}

/** Clamp n to [lo, hi] without rounding. */
function clamp(n, lo, hi) {
  return Math.min(hi, Math.max(lo, n));
}

/** Read and validate field by field (L15). Rules: PLAN.md L15. */
export function loadPrefs(storage) {
  let raw;
  try {
    raw = storage.getItem(KEY);
  } catch (_) {
    return { ...DEFAULTS };
  }
  if (raw == null) return { ...DEFAULTS };
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch (_) {
    return { ...DEFAULTS };
  }
  if (typeof parsed !== "object" || parsed === null) return { ...DEFAULTS };

  const key = NOTE_NAMES.includes(parsed.key) ? parsed.key : DEFAULTS.key;
  const progression = PROGRESSIONS.some((p) => p.id === parsed.progression) ? parsed.progression : DEFAULTS.progression;
  const style = STYLES.includes(parsed.style) ? parsed.style : DEFAULTS.style;
  const bpm = (typeof parsed.bpm === "number" && !isNaN(parsed.bpm))
    ? clampRound(parsed.bpm, 40, 240)
    : DEFAULTS.bpm;
  const volume = (typeof parsed.volume === "number" && !isNaN(parsed.volume))
    ? clamp(parsed.volume, 0, 1)
    : DEFAULTS.volume;

  return { key, progression, style, bpm, volume };
}

/** storage.setItem(KEY, JSON.stringify(prefs)) (L15). */
export function savePrefs(storage, prefs) {
  storage.setItem(KEY, JSON.stringify(prefs));
}
