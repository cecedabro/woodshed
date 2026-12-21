// /jam glue (SPEC 16): controls, prefs, JamPlayer and the chord display.
import { JamPlayer } from "./jam.js";
import { jamPlan } from "./jam-schedule.js";
import { loadPrefs, savePrefs } from "./jam-prefs.js";
import { PROGRESSIONS, chordsFor, scaleLink } from "./progressions.js";
import { scaleSummary } from "./theory.js";

const $ = (id) => document.getElementById(id);
const el = {
  key: $("jam-key"),
  progression: $("jam-progression"),
  bpm: $("jam-bpm"),
  volume: $("jam-volume"),
  start: $("jam-start"),
  chord: $("jam-chord"),
  next: $("jam-next"),
  bar: $("jam-bar"),
  scale: $("jam-scale"),
  linkScales: $("jam-link-scales"),
  linkListen: $("jam-link-listen"),
};
const styleRadios = () => document.querySelectorAll('input[name="style"]');

let prefs = loadPrefs(localStorage);
let ctx = null;
let player = null;
let timers = [];

function readControls() {
  prefs = {
    ...prefs,
    key: el.key.value,
    progression: el.progression.value,
    style: document.querySelector('input[name="style"]:checked')?.value ?? prefs.style,
    volume: Number(el.volume.value),
  };
}

function showControls() {
  el.key.value = prefs.key;
  el.progression.value = prefs.progression;
  styleRadios().forEach((r) => (r.checked = r.value === prefs.style));
  el.volume.value = String(prefs.volume);
  el.bpm.textContent = String(prefs.bpm);
}

function showScale() {
  const prog = PROGRESSIONS.find((p) => p.id === prefs.progression);
  el.scale.textContent = prog ? scaleSummary(prefs.key, prog.scale) : "";
  el.linkScales.href = scaleLink(prefs.progression, prefs.key, "scales");
  el.linkListen.href = scaleLink(prefs.progression, prefs.key, "listen");
}

function showIdle() {
  const chords = chordsFor(prefs.progression, prefs.key);
  el.chord.textContent = chords[0]?.name ?? "–";
  el.next.textContent = "\u00a0";
  el.bar.textContent = chords.length ? `${chords.length} bars` : "\u00a0";
}

function showBar({ bar, chord }) {
  const chords = chordsFor(prefs.progression, prefs.key);
  const next = chords[(bar + 1) % chords.length];
  el.chord.textContent = chord.name;
  el.next.textContent = next ? `Next: ${next.name}` : "\u00a0";
  el.bar.textContent = `Bar ${bar + 1} of ${chords.length}`;
}

function setLabel(text) {
  const span = el.start.querySelector("span");
  (span ?? el.start).textContent = text;
}

function changed() {
  readControls();
  savePrefs(localStorage, prefs);
  showScale();
  if (player?.playing) player.setPlan(jamPlan(prefs, 0));
  else showIdle();
}

function start() {
  if (!ctx) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    ctx = new Ctx();
    player = new JamPlayer(ctx);
    player.onBar((info) => {
      // the bar is scheduled up to 100 ms ahead: show it when it sounds
      const wait = Math.max(0, info.time - ctx.currentTime * 1000);
      timers.push(setTimeout(() => showBar(info), wait));
    });
  }
  if (ctx.state === "suspended") ctx.resume();
  player.setVolume(prefs.volume);
  player.start(jamPlan(prefs, ctx.currentTime * 1000 + 100));
  setLabel("Stop");
}

function stop() {
  player?.stop();
  timers.forEach(clearTimeout);
  timers = [];
  setLabel("Start");
  showIdle();
}

el.start.addEventListener("click", () => (player?.playing ? stop() : start()));
el.key.addEventListener("change", changed);
el.progression.addEventListener("change", changed);
styleRadios().forEach((r) => r.addEventListener("change", changed));
el.volume.addEventListener("input", () => {
  readControls();
  player?.setVolume(prefs.volume);
  savePrefs(localStorage, prefs);
});
document.querySelectorAll("[data-bpm]").forEach((btn) =>
  btn.addEventListener("click", () => {
    prefs.bpm = Math.max(40, Math.min(240, prefs.bpm + Number(btn.dataset.bpm)));
    el.bpm.textContent = String(prefs.bpm);
    changed();
  }),
);

showControls();
showScale();
showIdle();
