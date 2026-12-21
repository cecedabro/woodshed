// /listen glue (SPEC 18, docs/frontend.md §listen): input → pitch → steady notes → fretboard and score.
import { detectPitch } from "./pitch.js";
import { chooseDevice, errorMessage, inputConstraints, inputOptions } from "./audio-input.js";
import { createNoteTracker } from "./note-tracker.js";
import { createScoreboard, scoreText, statusText } from "./scoreboard.js";
import { degreeOf, scalesQuery } from "./theory.js";
import { fretPositions, fretboardModel } from "./fretboard.js";
import { markPlayed, renderFretboard } from "./fretboard-view.js";

const DEVICE_KEY = "woodshed_listen_device";
const MAX_FRET = 15;
const MAX_FPS = 15;

const page = document.getElementById("listen");
const a4 = Number(page.dataset.a4 || 440);
const el = {
  toggle: document.getElementById("listen-toggle"),
  device: document.getElementById("listen-device"),
  note: document.getElementById("listen-note"),
  status: document.getElementById("listen-status"),
  root: document.getElementById("listen-root"),
  scale: document.getElementById("listen-scale"),
  board: document.getElementById("fretboard"),
  score: document.getElementById("listen-score"),
  reset: document.getElementById("listen-reset"),
};

let ctx = null;
let stream = null;
let analyser = null;
let buffer = null;
let raf = null;
let last = 0;
let tracker = createNoteTracker();
let scoreboard = createScoreboard(el.root.value, el.scale.value);

function savedDevice() {
  try {
    return localStorage.getItem(DEVICE_KEY) ?? "";
  } catch {
    return "";
  }
}

function setLabel(text) {
  const span = el.toggle.querySelector("span");
  (span ?? el.toggle).textContent = text;
}

function showNote(name, octave) {
  el.note.replaceChildren(name);
  if (octave !== undefined) {
    const sub = document.createElement("sub");
    sub.textContent = String(octave);
    el.note.append(sub);
  }
}

// ---- fretboard and score
function drawBoard() {
  const root = el.root.value;
  const scale = el.scale.value;
  renderFretboard(document, el.board, fretboardModel(fretPositions(root, scale, MAX_FRET), MAX_FRET, "note"));
  history.replaceState(null, "", scalesQuery(root, scale));
}

function resetScore() {
  scoreboard = createScoreboard(el.root.value, el.scale.value);
  el.score.textContent = scoreText(scoreboard.summary());
}

function onScaleChange() {
  drawBoard();
  resetScore();
}

function handle(event) {
  if (!event) return;
  if (event.type === "on") {
    showNote(event.name, event.octave);
    markPlayed(el.board, event.midi);
    const { inScale } = scoreboard.add(event.midi);
    el.status.textContent = statusText(inScale, degreeOf(event.midi, el.root.value, el.scale.value));
    el.score.textContent = scoreText(scoreboard.summary());
  } else if (event.type === "off") {
    showNote("\u2013");
    markPlayed(el.board, null);
    el.status.textContent = "Play a note";
  }
}

// ---- input
function loop(timestamp) {
  raf = requestAnimationFrame(loop);
  if (timestamp - last < 1000 / MAX_FPS || !analyser) return;
  last = timestamp;
  analyser.getFloatTimeDomainData(buffer);
  handle(tracker.push(detectPitch(buffer, ctx.sampleRate), a4));
}

async function fillDevices() {
  const devices = await navigator.mediaDevices.enumerateDevices();
  const options = inputOptions(devices);
  const current = stream?.getAudioTracks()[0]?.getSettings?.().deviceId ?? "";
  const chosen = chooseDevice(options, savedDevice()) || chooseDevice(options, current);
  const nodes = [new Option("Default input", "")];
  for (const o of options) nodes.push(new Option(o.label, o.value));
  el.device.replaceChildren(...nodes);
  el.device.value = chosen;
}

function stop() {
  if (raf) cancelAnimationFrame(raf);
  raf = null;
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
  ctx?.close();
  ctx = null;
  analyser = null;
  tracker = createNoteTracker();
  markPlayed(el.board, null);
  showNote("\u2013");
  setLabel("Start listening");
}

async function start(deviceId = el.device.value) {
  try {
    stream = await navigator.mediaDevices.getUserMedia(inputConstraints(deviceId));
  } catch (error) {
    el.status.textContent = errorMessage(error);
    if (deviceId && (error?.name === "NotFoundError" || error?.name === "OverconstrainedError")) {
      el.device.value = "";
    }
    return;
  }
  const Ctx = window.AudioContext || window.webkitAudioContext;
  ctx = new Ctx();
  analyser = ctx.createAnalyser();
  analyser.fftSize = 4096;
  buffer = new Float32Array(analyser.fftSize);
  ctx.createMediaStreamSource(stream).connect(analyser);
  last = 0;
  raf = requestAnimationFrame(loop);
  setLabel("Stop listening");
  el.status.textContent = "Play a note";
  fillDevices().catch(() => {});
}

el.toggle.addEventListener("click", () => (stream ? stop() : start()));
el.device.addEventListener("change", () => {
  try {
    localStorage.setItem(DEVICE_KEY, el.device.value);
  } catch {
    // private mode: not saved
  }
  if (stream) {
    stop();
    start(el.device.value);
  }
});
el.root.addEventListener("change", onScaleChange);
el.scale.addEventListener("change", onScaleChange);
el.reset.addEventListener("click", resetScore);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && stream) stop();
});

// the saved device is tried on the first start
const saved = savedDevice();
if (saved) {
  el.device.append(new Option("Last used input", saved));
  el.device.value = saved;
}
drawBoard();
resetScore();
