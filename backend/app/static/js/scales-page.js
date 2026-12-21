// /scales glue (SPEC 15.2): fretboard, notes line and the query string follow the controls.
import { scaleSummary, scalesQuery } from "./theory.js";
import { fretPositions, fretboardModel } from "./fretboard.js";
import { renderFretboard } from "./fretboard-view.js";

const MAX_FRET = 15;
const rootEl = document.getElementById("scale-root");
const scaleEl = document.getElementById("scale-id");
const board = document.getElementById("fretboard");
const notesEl = document.getElementById("scale-notes");
const listenLink = document.getElementById("scale-link-listen");

function labels() {
  return document.querySelector('input[name="labels"]:checked')?.value ?? "note";
}

function update() {
  const root = rootEl.value;
  const scale = scaleEl.value;
  renderFretboard(document, board, fretboardModel(fretPositions(root, scale, MAX_FRET), MAX_FRET, labels()));
  notesEl.textContent = scaleSummary(root, scale);
  const query = scalesQuery(root, scale);
  if (listenLink) listenLink.href = "/listen" + query;
  history.replaceState(null, "", query);
}

rootEl.addEventListener("change", update);
scaleEl.addEventListener("change", update);
document.querySelectorAll('input[name="labels"]').forEach((r) => r.addEventListener("change", update));
update();
