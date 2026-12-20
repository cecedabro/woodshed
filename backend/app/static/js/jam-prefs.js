// Remembered jam settings, pure (storage is passed in). See SPEC 16.4.
export const KEY = "woodshed_jam";
export const DEFAULTS = { key: "A", progression: "blues12", style: "shuffle", bpm: 90, volume: 0.7 };

/** Read and validate field by field (L15). Rules: PLAN.md L15. */
export function loadPrefs(storage) {
  throw new Error("not implemented: L15");
}

/** storage.setItem(KEY, JSON.stringify(prefs)) (L15). */
export function savePrefs(storage, prefs) {
  throw new Error("not implemented: L15");
}
