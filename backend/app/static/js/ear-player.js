// Speed, time and marker helpers for practising by ear, pure. See docs/frontend.md §ear.
export const RATES = [0.5, 0.6, 0.7, 0.8, 0.9, 1];
export const MAX_MARKERS = 20;

/** 0.25..1.5, rounded to 2 decimals; NaN -> 1 (L17). */
export function clampRate(r) {
  throw new Error("not implemented: L17");
}

/** Seconds -> "m:ss", seconds floored; negative or NaN -> "0:00" (L17). */
export function formatTime(seconds) {
  throw new Error("not implemented: L17");
}

/** New sorted list; rules in docs/frontend.md §ear (L18). Never changes `list`. */
export function addMarker(list, t, label) {
  throw new Error("not implemented: L18");
}

/** New list without `index`; out of range -> the same list (L18). */
export function removeMarker(list, index) {
  throw new Error("not implemented: L18");
}

/** Key `woodshed_markers_<id>`; anything but an array of {t: number, label: string} -> [] (L19). */
export function loadMarkers(storage, attachmentId) {
  throw new Error("not implemented: L19");
}

export function saveMarkers(storage, attachmentId, list) {
  throw new Error("not implemented: L19");
}

/** [{index, label, time: formatTime(t)}] in list order (L19). */
export function markerRows(list) {
  throw new Error("not implemented: L19");
}
