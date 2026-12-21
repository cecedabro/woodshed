// Speed, time and marker helpers for practising by ear, pure. See docs/frontend.md §ear.
export const RATES = [0.5, 0.6, 0.7, 0.8, 0.9, 1];
export const MAX_MARKERS = 20;

/** 0.25..1.5, rounded to 2 decimals; NaN -> 1 (L17). */
export function clampRate(r) {
  if (typeof r !== "number" || isNaN(r)) return 1;
  return Math.round(Math.max(0.25, Math.min(1.5, r)) * 100) / 100;
}

/** Seconds -> "m:ss", seconds floored; negative or NaN -> "0:00" (L17). */
export function formatTime(seconds) {
  if (typeof seconds !== "number" || isNaN(seconds) || seconds < 0) return "0:00";
  const totalSeconds = Math.floor(seconds);
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

/** New sorted list; rules in docs/frontend.md §ear (L18). Never changes `list`. */
export function addMarker(list, t, label) {
  if (list.length >= MAX_MARKERS) return list;
  const roundedT = Math.round(t * 10) / 10;
  const trimmed = (label ?? "").trim();
  const markerLabel = trimmed || "Mark";
  // Check if a marker within 0.5s already exists
  const existingIdx = list.findIndex(m => Math.abs(m.t - roundedT) < 0.5);
  if (existingIdx !== -1) {
    const result = list.map((m, i) =>
      i === existingIdx ? { ...m, label: markerLabel } : m
    );
    return result;
  }
  const newMarker = { t: roundedT, label: markerLabel };
  const result = [...list, newMarker].sort((a, b) => a.t - b.t);
  return result;
}

/** New list without `index`; out of range -> the same list (L18). */
export function removeMarker(list, index) {
  if (index < 0 || index >= list.length) return list;
  return list.filter((_, i) => i !== index);
}

/** Key `woodshed_markers_<id>`; anything but an array of {t: number, label: string} -> [] (L19). */
export function loadMarkers(storage, attachmentId) {
  const key = `woodshed_markers_${attachmentId}`;
  const raw = storage.getItem(key);
  if (raw === null || raw === undefined) return [];
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return [];
  }
  if (!Array.isArray(parsed)) return [];
  const result = [];
  for (const m of parsed) {
    if (typeof m.t !== "number" || typeof m.label !== "string") return [];
    result.push({ t: m.t, label: m.label });
  }
  return result;
}

/** Save `list` to `woodshed_markers_<attachmentId>` in `storage` (L19). */
export function saveMarkers(storage, attachmentId, list) {
  const key = `woodshed_markers_${attachmentId}`;
  storage.setItem(key, JSON.stringify(list));
}

/** [{index, label, time: formatTime(t)}] in list order (L19). */
export function markerRows(list) {
  return list.map((m, i) => ({ index: i, label: m.label, time: formatTime(m.t) }));
}
