// Draws a fretboard model as SVG (docs/frontend.md §theory). Classes and geometry only, never colours.

const SVG_NS = "http://www.w3.org/2000/svg";

function el(doc, tag, attrs) {
  const node = doc.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  return node;
}

/** Clear `parent` and append one <svg class="fretboard"> built from `model` (fretboardModel). */
export function renderFretboard(doc, parent, model) {
  const svg = el(doc, "svg", {
    viewBox: `0 0 ${model.width} ${model.height}`,
    class: "fretboard",
    role: "img",
    "aria-label": "Fretboard",
  });
  for (const s of model.shapes) {
    if (s.kind === "string" || s.kind === "fret") {
      svg.append(el(doc, "line", { x1: s.x1, y1: s.y1, x2: s.x2, y2: s.y2, class: s.cls }));
    } else if (s.kind === "inlay") {
      svg.append(el(doc, "circle", { cx: s.cx, cy: s.cy, r: s.r, class: s.cls }));
    } else if (s.kind === "dot") {
      svg.append(el(doc, "circle", { cx: s.cx, cy: s.cy, r: s.r, class: s.cls, "data-midi": s.midi }));
      if (s.label) {
        const text = el(doc, "text", { x: s.cx, y: s.cy, class: "fb-dot-label" });
        text.textContent = s.label;
        svg.append(text);
      }
    }
  }
  parent.replaceChildren(svg);
}

/** Mark the dots whose data-midi equals `midi` as played; null only clears. */
export function markPlayed(parent, midi) {
  for (const dot of parent.querySelectorAll(".fb-dot")) {
    dot.classList.remove("is-played");
    if (midi !== null && midi !== undefined && dot.getAttribute("data-midi") === String(midi)) {
      dot.classList.add("is-played");
    }
  }
}
