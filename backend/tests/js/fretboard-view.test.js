import { test } from "node:test";
import assert from "node:assert/strict";
import { renderFretboard, markPlayed } from "../../app/static/js/fretboard-view.js";
import { fretPositions, fretboardModel } from "../../app/static/js/fretboard.js";

function fakeDoc() {
  return {
    createElementNS(ns, tag) {
      const node = {
        ns, tag, attrs: {}, children: [], textContent: "", classes: new Set(),
        setAttribute(k, v) { this.attrs[k] = v; if (k === "class") this.classes = new Set(v.split(" ")); },
        getAttribute(k) { return this.attrs[k]; },
        append(...c) { this.children.push(...c); },
      };
      node.classList = {
        add: (c) => node.classes.add(c),
        remove: (c) => node.classes.delete(c),
        contains: (c) => node.classes.has(c),
      };
      return node;
    },
  };
}

function fakeParent() {
  return {
    children: [],
    replaceChildren(...c) { this.children = c; },
    querySelectorAll(sel) {
      assert.equal(sel, ".fb-dot");
      const svg = this.children[0];
      return svg ? svg.children.filter((c) => c.tag === "circle" && c.classes.has("fb-dot")) : [];
    },
  };
}

const model = () => fretboardModel(fretPositions("A", "minor_pentatonic", 12), 12);

test("renders one svg with strings, frets, dots and labels", () => {
  const parent = fakeParent();
  renderFretboard(fakeDoc(), parent, model());
  assert.equal(parent.children.length, 1);
  const svg = parent.children[0];
  assert.equal(svg.tag, "svg");
  assert.equal(svg.attrs.viewBox, "0 0 720 170");
  assert.equal(svg.attrs.class, "fretboard");
  const lines = svg.children.filter((c) => c.tag === "line");
  assert.equal(lines.filter((c) => c.classes.has("fb-string")).length, 6);
  assert.equal(lines.filter((c) => c.classes.has("fb-fret")).length, 13);
  const dots = svg.children.filter((c) => c.tag === "circle" && c.attrs.class.startsWith("fb-dot"));
  assert.equal(dots.length, 35);
  assert.ok(dots.every((d) => d.attrs["data-midi"] !== undefined));
  const labels = svg.children.filter((c) => c.tag === "text");
  const withLabel = model().shapes.filter((s) => s.kind === "dot" && s.label);
  assert.equal(labels.length, withLabel.length);
  assert.deepEqual(labels.map((t) => t.textContent), withLabel.map((s) => s.label));
  // each label directly follows its dot
  for (const t of labels) {
    const i = svg.children.indexOf(t);
    assert.ok(svg.children[i - 1].classes.has("fb-dot"));
  }
});

test("re-rendering replaces instead of appending", () => {
  const parent = fakeParent();
  const doc = fakeDoc();
  renderFretboard(doc, parent, model());
  renderFretboard(doc, parent, model());
  assert.equal(parent.children.length, 1);
});

test("markPlayed marks the matching dots and null clears", () => {
  const parent = fakeParent();
  renderFretboard(fakeDoc(), parent, model());
  markPlayed(parent, 69);
  const dots = parent.querySelectorAll(".fb-dot");
  const played = dots.filter((d) => d.classList.contains("is-played"));
  assert.ok(played.length > 0);
  assert.ok(played.every((d) => d.attrs["data-midi"] === "69"));
  assert.equal(played.length, dots.filter((d) => d.attrs["data-midi"] === "69").length);
  markPlayed(parent, 72);
  assert.ok(dots.filter((d) => d.classList.contains("is-played")).every((d) => d.attrs["data-midi"] === "72"));
  markPlayed(parent, null);
  assert.equal(dots.filter((d) => d.classList.contains("is-played")).length, 0);
});
