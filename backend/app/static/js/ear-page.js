// Practise-by-ear glue (SPEC 17, docs/frontend.md §ear): speed, A–B loop, markers.
import { createLooper } from "./looper.js";
import {
  addMarker,
  clampRate,
  formatTime,
  loadMarkers,
  markerRows,
  removeMarker,
  saveMarkers,
} from "./ear-player.js";

const root = document.getElementById("ear");
const audio = document.getElementById("ear-audio");
const loopEl = document.getElementById("ear-loop");
const markersEl = document.getElementById("ear-markers");
const attachmentId = root.dataset.attachmentId;
const looper = createLooper();
let markers = loadMarkers(localStorage, attachmentId);
let raf = null;

// ---- speed
function setRate(value) {
  audio.playbackRate = clampRate(Number(value));
  audio.preservesPitch = true;
  audio.webkitPreservesPitch = true;
  audio.mozPreservesPitch = true;
}
document.querySelectorAll('input[name="rate"]').forEach((r) =>
  r.addEventListener("change", () => setRate(r.value)),
);
// the browser resets playbackRate when a new source loads
audio.addEventListener("loadedmetadata", () => {
  setRate(document.querySelector('input[name="rate"]:checked')?.value ?? 1);
});

// ---- loop
function showLoop(message) {
  if (message) loopEl.textContent = message;
  else if (looper.active()) loopEl.textContent = `A ${formatTime(looper.a)} – B ${formatTime(looper.b)}`;
  else if (looper.a !== null) loopEl.textContent = `A ${formatTime(looper.a)} – set B`;
  else loopEl.textContent = "No loop";
}
document.getElementById("ear-set-a").addEventListener("click", () => {
  looper.setA(audio.currentTime);
  showLoop();
});
document.getElementById("ear-set-b").addEventListener("click", () => {
  if (looper.setB(audio.currentTime)) {
    audio.currentTime = looper.a;
    showLoop();
  } else {
    showLoop(looper.a === null ? "Set A first" : "B must be at least 0.5 s after A");
  }
});
document.getElementById("ear-clear").addEventListener("click", () => {
  looper.clear();
  showLoop();
});

function watchLoop() {
  const seek = looper.wrap(audio.currentTime);
  if (seek !== null) audio.currentTime = seek;
  raf = audio.paused ? null : requestAnimationFrame(watchLoop);
}
audio.addEventListener("play", () => {
  if (raf === null) raf = requestAnimationFrame(watchLoop);
});

// ---- markers (the one place JS builds rows; same classes as ui.row / ui.button)
function button(label, aria, kind) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = kind ? `btn btn-${kind} btn-small` : "btn btn-small";
  b.setAttribute("aria-label", aria);
  const span = document.createElement("span");
  span.textContent = label;
  b.append(span);
  return b;
}

function renderMarkers() {
  const rows = markerRows(markers).map(({ index, label, time }) => {
    const row = document.createElement("div");
    row.className = "row";
    const main = document.createElement("span");
    main.className = "row-main";
    const title = document.createElement("span");
    title.className = "row-title";
    title.textContent = label;
    const sub = document.createElement("span");
    sub.className = "row-sub";
    sub.textContent = time;
    main.append(title, sub);
    const go = button("Play", `Play from ${time}`);
    go.addEventListener("click", () => {
      audio.currentTime = markers[index].t;
      audio.play();
    });
    const del = button("Remove", `Remove ${label} at ${time}`, "ghost");
    del.addEventListener("click", () => {
      markers = removeMarker(markers, index);
      saveMarkers(localStorage, attachmentId, markers);
      renderMarkers();
    });
    row.append(main, go, del);
    return row;
  });
  markersEl.replaceChildren(...rows);
  markersEl.hidden = rows.length === 0;
}

document.getElementById("ear-marker").addEventListener("click", () => {
  markers = addMarker(markers, audio.currentTime, `Mark ${markers.length + 1}`);
  saveMarkers(localStorage, attachmentId, markers);
  renderMarkers();
});

renderMarkers();
showLoop();
