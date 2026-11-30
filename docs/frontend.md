# Frontend

Server-rendered Jinja2 pages with HTMX, served by the FastAPI app. No SPA, no build step,
no npm packages. Look and feel: `docs/design.md`.

## Rules
- Templates in `backend/app/templates/`, all extending `base.html` and built from the
  `_ui.html` macros (docs/design.md; `tests/test_ui_rules.py` checks). Static files in
  `backend/app/static/` (mounted at `/static`). Pages must render useful content without JS;
  JS adds the timer, metronome, recorder and tab rendering.
- No inline `<script>` and no `on*=` attributes (the CSP forbids them). Pass data to JS with
  `data-*` attributes (JSON in a `data-` attribute is fine, escaped by Jinja).
- HTMX for partial updates (routine editor, notes, take notes). Forms work as plain POSTs
  too where practical (POST → 303 redirect → GET).
- Every control has a `<label>`; buttons are real `<button>`s; touch targets ≥ 48 px.

## §vendor
Vendored by hand (the agent cannot download): `static/vendor/htmx.min.js` (2.0.11) and
`static/vendor/alphatab/` (alphaTab 1.9.0: `alphaTab.min.js`, `font/Bravura.woff2|woff`,
licences). Do not add or edit vendored files.

## §js
Browser code is ES modules in `static/js/`, loaded with `<script type="module" src=...>`.
Split every feature into a **pure module** (no DOM, no `window`, no real clock or audio;
all inputs are arguments) and a **glue module** (reads the DOM, wires events, calls the pure one).
Pure modules are unit-tested in `backend/tests/js/<name>.test.js` with `node:test` and
`node:assert/strict`. Time is always passed in as milliseconds (`now`), so tests never sleep.

Module contracts (names fixed; later tasks build on them):

`timer.js` — countdown for one block.
```js
export function createTimer(plannedSeconds)   // state: not started
// methods: start(now), pause(now), resume(now), addSeconds(n),
// remaining(now) -> seconds left (>= 0, float), played(now) -> seconds counted while running,
// isDone(now) -> remaining(now) === 0, isRunning() -> bool
```
Paused time is not played time. `addSeconds(60)` is the "+1 min" button.
**Units:** `now` is milliseconds (`Date.now()`), `plannedSeconds`, `remaining()` and `played()`
are seconds. So `t.start(1_000_000); t.remaining(1_001_000) === 59` for a 60 s block. Tests use
realistic millisecond values like these, never small numbers that hide a unit mix-up.

`metronome.js` — scheduling maths plus a thin audio wrapper.
```js
export function clampBpm(bpm)                        // round, clamp to 20..400
export function beatTimes(startTime, bpm, beatsPerBar, fromBeat, untilTime)
// -> [{time, beat, accent}] for every beat index >= fromBeat with time < untilTime;
//    beat k is at startTime + k*60/bpm; accent when k % beatsPerBar === 0
export function tapTempo(tapsMs)                     // -> bpm from the last 4 taps, or null;
//    taps more than 2000 ms apart restart the sequence
export class Metronome { constructor(audioContext) ... start(bpm), stop(), setBpm(bpm), setBeatsPerBar(n), setVolume(v) }
```
The `Metronome` class uses the standard look-ahead pattern: a 25 ms `setInterval` asks
`beatTimes` for beats in the next 100 ms and schedules short oscillator clicks at those exact
`audioContext.currentTime` values (1000 Hz accent, 800 Hz other beats, 30 ms). Create or
`resume()` the `AudioContext` inside a click handler (iOS needs a user gesture).
`start(bpm)` stores `startTime = ctx.currentTime * 1000 + 50` once; every tick calls
`beatTimes(startTime, bpm, beatsPerBar, nextBeat, now + 100)` with that same `startTime`, so
beat k stays at `startTime + k·60000/bpm`. `setBpm` restarts the count: new `startTime` = the
time of the next unscheduled beat, `nextBeat = 0`. `onBeat(callback)` lets the glue light
`.beats` (called with `{beat, accent}` from the tick that schedules it).

`runner.js` — the session runner logic, pure.
```js
export function createRunner(blocks, deps)
// blocks: [{item_id, title, planned_seconds, start_bpm}] ; deps: {api, now, cue}
// api.startSession() -> Promise<id>; api.logBlock(id, payload); api.finish(id) -> Promise<summary>
// methods: start(), tick() (called every 250 ms by the glue), pause(), resume(), skip(),
// addMinute(), setBpm(bpm), finish(), current() -> {index, title, remaining, bpm, paused, done}
```
On `tick()` when the current timer is done: call `deps.cue()`, log the block
(`{item_id, position, planned_seconds, played_seconds, bpm}`; `played_seconds` is a whole
number), start the next block's timer at that block's `start_bpm`. The server builds
`start_bpm` (block BPM, else the item's `current_bpm`, else 80) and the `data-blocks` JSON with
`json.dumps`; the browser never decides the start BPM.
`skip()` logs the block with what was played so far. After the last block, `finish()` runs
automatically. The glue (`run-page.js`) owns the DOM, the `Metronome`, the wake lock
(`navigator.wakeLock?.request("screen")`, re-requested on `visibilitychange`) and `fetch`.

`recorder.js` — `export function pickMimeType(isTypeSupported)` returns the first supported of
`audio/webm;codecs=opus`, `audio/mp4`, `audio/ogg;codecs=opus`, or `""`. The glue records with
`MediaRecorder`, stops after 600 s, and uploads with `FormData` to `/api/items/{id}/takes`.

`pitch.js` — tuner maths, pure (SPEC 13).
```js
export function detectPitch(samples, sampleRate)   // Float32Array -> Hz (float) or null
export function noteFor(freq, a4 = 440)            // -> {name: "A", octave: 2, cents: -3.1, midi: 45}
export const STANDARD = [["E2", 82.41], ["A2", 110.0], ["D3", 146.83], ["G3", 196.0], ["B3", 246.94], ["E4", 329.63]]
export function nearestString(freq)               // -> index into STANDARD
```
`detectPitch`: RMS < 0.01 → null. Autocorrelation over lags for 60–1200 Hz
(`sampleRate/1200 … sampleRate/60`), normalised; take the first peak above 0.9 × the best
(this avoids octave errors), refine with parabolic interpolation, return `sampleRate / lag`.
Names use sharps: C C# D D# E F F# G G# A A# B; `midi = round(69 + 12·log2(f/a4))`,
`cents = 1200·log2(f / (a4·2^((midi−69)/12)))`. `tuner.js` (glue): `getUserMedia({audio:
{echoCancellation: false, noiseSuppression: false, autoGainControl: false}})`, an
`AnalyserNode` with `fftSize = 4096`, read `getFloatTimeDomainData` at most 15 times a second
(requestAnimationFrame + time check), smooth the frequency over the last 3 readings, set the
`--cents` property on `#tuner-meter`, toggle `is-in-tune` (|cents| ≤ 5) and `is-idle`
(null pitch). Reference tones: an `OscillatorNode` (sine) for 2 s with a 50 ms fade in/out.
Stop: stop all tracks, close the context; also on `visibilitychange` to hidden.

## §alphatab (SPEC 3.6)
Tab page: `<div id="tab" data-file="/media/attachment/{id}">`, then
`<script src="/static/vendor/alphatab/alphaTab.min.js">` (classic script, defines global
`alphaTab`) and `<script type="module" src="/static/js/tab.js">`. In `tab.js`:
```js
const el = document.getElementById("tab");
const api = new alphaTab.AlphaTabApi(el, {
  core: { fontDirectory: "/static/vendor/alphatab/font/", useWorkers: false },
  player: { enablePlayer: false },
});
const res = await fetch(el.dataset.file);
api.load(new Uint8Array(await res.arrayBuffer()));
```
Verified to work under the app's CSP. Do **not** use `core.file` (it did not load in testing)
and keep `useWorkers: false` (workers clash with the CSP). Show a friendly message from
`api.error.on(...)`. A small MusicXML file for tests is in `tests/fixtures/sample.musicxml`.

## §pages
`/` home (routine buttons, week progress), `/library`, `/items/{id}` (+ `/new`, `/edit`, `/tab/…`,
`/compare`), `/items/lookup` (fragment), `/routines` (+ editor), `/run/{routine_id}`,
`/run/item/{id}`, `/tuner`, `/metronome`, `/scales`, `/jam`, `/listen`, `/items/{id}/ear/{attachment_id}`, `/progress`, `/settings`, `/styleguide`, `/login`.
Every page follows a recipe in `docs/design.md`.
Route handlers stay thin: they call Python functions that return plain data, and templates only display.

## §pwa (SPEC 10.3)
`/manifest.webmanifest` and `/sw.js` are served from the root (a service worker's scope is its
own path). Icons are PNGs in `static/icons/`, generated once by a stdlib script
(`backend/scripts/make_icons.py`, `zlib` + `struct`) and committed. `base.html` links the
manifest, `apple-touch-icon`, `theme-color`, and `apple-mobile-web-app-capable`.

## Testing
Render pages with the TestClient and assert on the HTML (`html.parser` from the stdlib when
structure matters): expected titles and values, empty states, `data-*` wiring, script tags.
JS logic is tested in node (see §js). Never assert pixel styling.

## §theory (SPEC 15) — `theory.js`, `fretboard.js`, `fretboard-view.js`
All pure except the view. Notes use sharps only: `NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]`;
a pitch class (pc) is 0–11, C = 0. `TUNING = [40, 45, 50, 55, 59, 64]` (MIDI of E2 A2 D3 G3 B3 E4; string 0 is the low E).
```js
export const SCALES = [   // id, display name, semitone steps from the root
  {id: "major", name: "Major", steps: [0,2,4,5,7,9,11]},
  {id: "minor", name: "Natural minor", steps: [0,2,3,5,7,8,10]},
  {id: "major_pentatonic", name: "Major pentatonic", steps: [0,2,4,7,9]},
  {id: "minor_pentatonic", name: "Minor pentatonic", steps: [0,3,5,7,10]},
  {id: "blues", name: "Blues", steps: [0,3,5,6,7,10]},
  {id: "dorian", name: "Dorian", steps: [0,2,3,5,7,9,10]},
  {id: "mixolydian", name: "Mixolydian", steps: [0,2,4,5,7,9,10]},
  {id: "phrygian", name: "Phrygian", steps: [0,1,3,5,7,8,10]},
  {id: "lydian", name: "Lydian", steps: [0,2,4,6,7,9,11]},
  {id: "harmonic_minor", name: "Harmonic minor", steps: [0,2,3,5,7,8,11]},
]
export function rootIndex(name)              // "A" -> 9; unknown -> -1
export function scaleNotes(root, scaleId)    // ("A","minor_pentatonic") -> ["A","C","D","E","G"]; unknown -> []
export function midiName(midi)               // 40 -> {name: "E", octave: 2}; 60 -> {name: "C", octave: 4}
export function inScale(midi, root, scaleId) // pitch class of midi is in the scale
export function degreeOf(midi, root, scaleId) // 1-based position in the scale, or null when outside
export function scaleSummary(root, scaleId)  // "A minor pentatonic: A C D E G" (display name lower-cased except the root)
```
`fretboard.js`:
```js
export function fretPositions(root, scaleId, maxFret = 15)
// every {string, fret, midi, note, degree, isRoot} with fret 0..maxFret whose note is in the scale;
// ordered by string then fret; midi = TUNING[string] + fret
export function positionsFor(midi, maxFret = 15)   // [{string, fret}] where the note can be played, by string
export function fretboardModel(positions, maxFret = 15, labels = "note")
// -> {width, height, shapes}; shapes are plain objects the view turns into SVG (see below)
```
Geometry of `fretboardModel` (viewBox `0 0 720 170`): the nut is at x = 30; `fw = (720 - 40) / maxFret`; fret
line k (1..maxFret) at x = 30 + k·fw; a dot at fret f ≥ 1 is centred at x = 30 + (f − 0.5)·fw, an open
string (f = 0) at x = 15; string s is at y = 20 + (5 − s)·26 (high E on top). Shapes:
`{kind: "string", x1, y1, x2, y2, cls: "fb-string"}` (x from 30 to 710), `{kind: "fret", x1, y1, x2, y2, cls: "fb-fret"}`
(y from 20 to 150; the nut, k = 0, has `cls: "fb-fret fb-nut"`), `{kind: "inlay", cx, cy, r: 4, cls: "fb-inlay"}`
(single dots at frets 3, 5, 7, 9, 15 at y = 85 and two at fret 12 at y = 59 and 111, only when ≤ maxFret),
`{kind: "dot", cx, cy, r: 10, cls: "fb-dot" (+ " is-root" for roots), label}` per position, where `label` is the
note name (`labels = "note"`), the degree number as a string (`"degree"`) or `""` (`"none"`).
`fretboard-view.js`: `renderFretboard(doc, parent, model)` clears `parent` and appends one `<svg viewBox="0 0 W H"
class="fretboard" role="img" aria-label="Fretboard">` built with `doc.createElementNS("http://www.w3.org/2000/svg", …)`
and `setAttribute`: `<line>` for string/fret, `<circle>` for inlay/dot, and a `<text class="fb-dot-label">` centred
on each dot that has a label. It sets classes and geometry only, never colours or `style` (docs/design.md rules);
the colours live in `pages.css` as `.fb-string {stroke: var(--c-line)}` and so on, using tokens only. The
view also exports `markPlayed(parent, midi)`: removes `is-played` from every `.fb-dot`, then adds it to the dots
whose `data-midi` equals `midi` (each dot gets `data-midi`); `markPlayed(parent, null)` only clears.

## §jam (SPEC 16) — `progressions.js`, `groove.js`, `jam-schedule.js`, `jam.js`
Chord quality codes: `""` major triad `[0,4,7]`, `"m"` `[0,3,7]`, `"7"` `[0,4,7,10]`, `"m7"` `[0,3,7,10]`.
```js
export const PROGRESSIONS = [  // bars: [offset from the key root in semitones, quality]
  {id: "blues12", name: "12-bar blues", scale: "blues",
   bars: [[0,"7"],[0,"7"],[0,"7"],[0,"7"],[5,"7"],[5,"7"],[0,"7"],[0,"7"],[7,"7"],[5,"7"],[0,"7"],[7,"7"]]},
  {id: "minor_blues", name: "Minor blues", scale: "blues",
   bars: [[0,"m7"],[0,"m7"],[0,"m7"],[0,"m7"],[5,"m7"],[5,"m7"],[0,"m7"],[0,"m7"],[7,"7"],[5,"m7"],[0,"m7"],[7,"7"]]},
  {id: "minor_vamp", name: "Minor vamp", scale: "dorian", bars: [[0,"m7"],[0,"m7"],[5,"7"],[5,"7"]]},
  {id: "rock_145", name: "Rock I – IV – V", scale: "major_pentatonic", bars: [[0,""],[5,""],[7,""],[5,""]]},
  {id: "minor_rock", name: "Minor rock i – ♭VII – ♭VI – ♭VII", scale: "minor_pentatonic", bars: [[0,"m"],[10,""],[8,""],[10,""]]},
  {id: "mixo_vamp", name: "Mixolydian I – ♭VII – IV", scale: "mixolydian", bars: [[0,""],[10,""],[5,""],[0,""]]},
  {id: "one_chord", name: "One-chord groove", scale: "minor_pentatonic", bars: [[0,"m7"],[0,"m7"],[0,"m7"],[0,"m7"]]},
]
export function chordsFor(progId, keyRoot)   // per bar {bar, pc, root, quality, name}: name = root + quality ("A7", "Am7", "D", "Em")
export function chordTones(pc, quality)      // pitch classes, e.g. (9, "7") -> [9, 1, 4, 7]
export function scaleLink(progId, keyRoot, page)  // "/scales?root=A&scale=blues"; page is "scales" or "listen"
```
`groove.js` (pure; a bar is 4 beats, positions are beats from the bar start):
```js
export const STYLES = ["shuffle", "rock"]
export function bassMidi(pc, step)    // lowest MIDI >= 28 (E1) with pitch class pc, plus step semitones: (9, 0) -> 33; (4, 0) -> 28; (9, 7) -> 40
export function voicing(chord)        // [48 + pc + each chord tone offset]: A7 (pc 9) -> [57, 61, 64, 67]
export function barEvents(style, chord)
// -> [{beat, voice, midi?, midis?, dur}] sorted by beat then voice order kick, snare, hat, bass, comp
```
Events per bar. `rock`: kick at 0 and 2; snare at 1 and 3; hat at every half beat (0, 0.5 … 3.5); bass on
every beat with the root (`bassMidi(pc, 0)`), dur 0.9. `shuffle`: kick 0 and 2; snare 1 and 3; hat at every beat k and
k + 2/3 (swing); bass on beats 0 to 3 with steps `[0, third, 7, sixth]` where third = 3 for qualities starting with "m", else 4,
and sixth = 10 for those, else 9; dur 0.9. Both: comp at beats 0 and 2, `midis = voicing(chord)`, dur 1.9. Drum
events have no `midi`; kick/snare/hat dur 0.1.
```js
export function jamEvents(plan, fromMs, untilMs)
// plan = {startTime (ms), bpm, style, chords (one chord per bar, loops)}
// every event with startTime + (barCount*4 + beat) * 60000/bpm in [fromMs, untilMs), sorted by time:
// {time, voice, midi?, midis?, dur (seconds), barCount, bar (barCount % chords.length), chord}
```
`jam.js`: `class JamPlayer { constructor(audioContext) ... start(plan), stop(), setPlan(plan), setVolume(v), onBar(cb) }`
with the same look-ahead pattern as `Metronome` (25 ms interval, 100 ms ahead, `jamEvents` with the same
`startTime`). A plan change takes effect at the next bar: the player keeps `nextBarTime` and rebuilds `startTime`
from it with `barCount` reset to 0. `onBar` is called with `{barCount, bar, chord}` from the tick that schedules a bar's beat 0.
Synthesis (all through one master `GainNode`): kick = sine 150 → 50 Hz in 80 ms, gain 1 → 0 in 150 ms; snare =
0.12 s of white noise through a 1800 Hz band-pass; hat = 0.04 s of noise through a 7000 Hz high-pass at gain 0.3;
bass = triangle at `440·2^((midi−69)/12)` Hz, with gain 0.6 ramping to 0 over `dur`; comp = per note a sawtooth through
a 1200 Hz low-pass at gain 0.12 each, ramping to 0 over `dur`. `dur` in beats is converted with `60/bpm`.

## §ear (SPEC 17) — `looper.js`, `ear-player.js`
```js
// looper.js
export function createLooper()   // {a: null, b: null}
// setA(t): a = t; a b earlier than a + 0.5 is cleared. setB(t): returns false (and changes nothing) when a is null or t < a + 0.5, else sets b and returns true.
// clear(): both null. active(): a and b both set. wrap(currentTime): the time to seek to (= a) when active and currentTime >= b, else null.
// ear-player.js
export const RATES = [0.5, 0.6, 0.7, 0.8, 0.9, 1]
export function clampRate(r)               // 0.25..1.5, rounded to 2 decimals; NaN -> 1
export function formatTime(seconds)        // 75.9 -> "1:15"; 5 -> "0:05"; 3600 -> "60:00"; negative or NaN -> "0:00"
export function addMarker(list, t, label)  // new list sorted by t; t rounded to 1 decimal; label trimmed, empty -> "Mark"; a marker within 0.5 s of an existing one replaces its label; a 21st marker is ignored (same list returned)
export function removeMarker(list, index)  // new list without that index (out of range: same list)
export function loadMarkers(storage, attachmentId)   // key `woodshed_markers_<id>`; bad JSON or wrong shape -> []
export function saveMarkers(storage, attachmentId, list)
```
The glue (`ear-page.js`) sets `audio.playbackRate`, and `audio.preservesPitch = true` (also `webkitPreservesPitch`
and `mozPreservesPitch`), checks the loop with `requestAnimationFrame` while playing (not `timeupdate`, which is too coarse),
and uses only classes, `hidden`, `aria-pressed` and text like every other page.

## §listen (SPEC 18) — `audio-input.js`, `note-tracker.js`, `scoreboard.js`
```js
// audio-input.js
export function inputConstraints(deviceId)   // {audio: {deviceId?: {exact: id}, echoCancellation: false, noiseSuppression: false, autoGainControl: false}}; deviceId only when non-empty
export function inputOptions(devices)        // MediaDeviceInfo-like objects -> [{value: deviceId, label}] for kind "audioinput" only; empty label -> "Input 1", "Input 2" … (counting inputs from 1)
export function chooseDevice(options, savedId)   // savedId when an option has that value, else ""
// note-tracker.js
export function createNoteTracker()   // push(freq | null, a4 = 440) -> event or null
// A note is "on" after 3 consecutive readings with the same rounded MIDI number (noteFor from pitch.js): returns {type: "on", midi, name, octave}.
// While a note is on, 2 consecutive nulls return {type: "off"}; 3 consecutive readings of a different MIDI return a new "on" (no "off" first). Anything else returns null.
// scoreboard.js
export function createScoreboard(root, scaleId)   // add(midi) -> {inScale: bool}; summary() -> {total, inScale, outside, percent (rounded, 0 when total is 0)}; reset()
```
`listen-page.js` uses `detectPitch` with the analyser at `fftSize = 4096`, at most 15 readings a second,
exactly like `tuner.js`. After permission is granted it re-reads `enumerateDevices()` (labels are empty before that).
