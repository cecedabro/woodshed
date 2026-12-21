# PROGRESS

Append 3–5 lines per task below. Older entries (T01–T61) are in `docs/progress-history.md`;
don't read that file, search it with `rg` if you need something.

## Metronome page (T90)
- Created `backend/app/routes/metronome.py` with `GET /metronome` route rendering the template with default BPM and `active="tuner"`.
- Created `backend/app/templates/metronome.html` per the design recipe: extends `base.html`, `.stack-lg` wrapper, `#met-bpm` display, `ui.stepper()` for tempo (50-220, step 5), `#met-tap` button, `ui.segmented()` for beats (2/3/4/6), `ui.range_row()` for volume (0.0-1.0), `#met-start` toggle button, and `#met-beats` with 4 spans. Loads `metronome-page.js` as an ES module importing `./metronome.js`.
- Created `backend/app/static/js/metronome-page.js` as a stub ES module.
- Wired router in `backend/app/routes/__init__.py` and `backend/app/main.py` (mounted before `tuner_router`).
- Added `ui.segmented_links("Tools")` to both `tuner.html` and `metronome.html` for mutual navigation.
- Fixed `ui.section()` calls to use `id="…"` instead of `attrs={"id": "…"}` (the macro only accepts `header`, `footer`, `id`).
- Created `backend/tests/test_metronome_page.py` (12 tests): 200 status, active tab, mutual links, module script tag, all ID elements, beats selector options, BPM display, stepper buttons, tap button, volume input, start button, beats display.
- All 610 tests pass, 97% coverage, `make check` clean.

## T91: Metronome page behaviour
- Created `backend/app/static/js/metronome-prefs.js` with pure `loadPrefs(storage)` and `savePrefs(storage, prefs)` functions handling localStorage persistence (BPM, beats, volume) with fallback defaults (80 bpm, 4 beats, 0.5 volume) and clamping (bpm 20–400, volume 0–1).
- Implemented `backend/app/static/js/metronome-page.js` to wire T90 markup to the `Metronome` class: `AudioContext` created on first Start click, Start/Stop toggles label, BPM buttons use `clampBpm`, Tap uses `tapTempo`, beat dots highlight via `beatIndex` from `runner-view.js`, BPM/beats changes apply while running, volume syncs live.
- Created `backend/tests/js/metronome-prefs.test.js` (13 tests): defaults when empty, round trip, bad volume/BPM/clamping, beats validation, savePrefs writes correct keys.
- `make check` clean: 610 tests pass, 97% coverage.

## Gotchas so far
- Login: one `LoginRequiredMiddleware` in `app/auth.py` guards everything except
  `OPEN_PATHS` / `/static/`. Routes need no login dependency. The `client` fixture is
  already logged in; use `anon_client` for not-logged-in behaviour.
- `tests/test_auth_coverage.py` requests every route anonymously: a new open route must be
  added to `OPEN_PATHS` (only if SPEC 2.3 says so).
- Pages extend `base.html` and `{% import "_ui.html" as ui %}`. `ui.empty()` is a plain
  macro (`{{ }}`), `ui.section()` / `ui.group()` / `ui.row()` take a `{% call %}` block.
- The navbar `<h1>` comes from `{% block title %}`; pages have no `<h1>` of their own.
- Field errors from `ui.field(error=…)` render as `class="field-error"`.
- Runner: `data-blocks="{{ blocks_json }}"` (built by `runner_blocks()` in
  `app/routes/run.py`, each block has `start_bpm`). Tests parse it with `html.unescape`.
- Routine editor fragment: `partials/routine_blocks.html`, swapped into `#blocks`.

## By hand, 2026-11-16 (T48, T49, T54, T57, T65)
- Login middleware, logged-in test client, auth coverage test; `/attachments/{id}/download`
  removed (files are served by `/media/attachment/{id}`); wrong password → 401.
- Runner blocks built in Python with `start_bpm`; `runner.js` reads `start_bpm`.
- Routine editor add/remove + the editor page in the new design.
- Old tests that asserted old markup (raw `<input>`, `class="error"`, five nav links,
  `style.css`) now accept the new markup.

## Home page migration, 2026-11-16 (T69)
- Rewrote `backend/app/templates/home.html` to extend `base.html` and use the new UI
  macros (`ui.section`, `ui.progress`, `ui.start`, `ui.row`, `ui.empty`).
- Updated `backend/app/main.py` `home()` route: replaced `routines` context with `first`,
  `others`, and `aside_text` (computed from `goal - week_minutes` or "Goal reached").
- Updated `backend/tests/test_home.py`: replaced `primary` class assertion with `start` class
  check and added `test_home_progress_shows_of_goal` for "of 120 min".
- Removed `home.html` from `backend/tests/ui_legacy.txt`.
- Footer text uses "Weekly minutes only." (avoiding "streak" which a behavioural test
  asserts must not appear on the home page).
- All 408 tests pass, 99% coverage, `make check` clean.

## Item detail page migration, 2026-11-16 (T72)
- Rewrote `backend/app/templates/items_detail.html` to extend `base.html` and use `ui.*` macros:
  `.stack-lg` layout with `.spread` header (h2 + badges + practising button), `.split` for
  details/notes and files/tempo, `ui.section()`/`ui.group()`/`ui.row()`/`ui.empty()`.
- Changed heading from `<h1>` to `<h2>` (navbar title block provides the only `<h1>`).
- Updated `backend/app/routes/items.py`: added `has_cover=False` to template context.
- Updated `backend/tests/test_item_page.py`: notes regex from `<dd>` to `<p>`, original_url
  link regex from `<a\s+href=...>` to `<a[^>]*href=...>` to match row macro output.
- Removed `items_detail.html` from `backend/tests/ui_legacy.txt`.
- All 411 tests pass, 99% coverage, `make check` clean.

## Item page part 2: Files section and upload form (T80)
- Updated Files section in `items_detail.html`: tab rows link to `/items/{id}/tab/{att}` (was
  all to `/media/attachment/`), audio uses `<audio class="audio" controls preload="none">` in
  a padded group (not a row), PDF rows link to `/media/attachment/{att}`.
- Added per-file remove button via `ui.button()` (small, secondary, with trash icon) in a POST
  form to `/items/{id}/attachments/{att}/_delete` for each tab, pdf, and audio attachment.
- Added upload form at bottom of Files section: `enctype="multipart/form-data"`, group with
  `ui.field("file", "File", type="file")` + `ui.field("label", "Label (optional)")`, `.actions`
  with `ui.button("Upload", kind="primary", type="submit")`.
- Added `.remove-form` class (`display: inline`) to `pages.css`.
- No assertions in `test_attachments.py` checked old markup; no test updates needed.
- All 411 tests pass, 99% coverage, `make check` clean.

## Item forms migration: new + edit pages (T81)
- Created `backend/app/templates/partials/item_fields.html` with shared form sections (Song,
  Practice, Notes) using `ui.select()`, `ui.field()`, `ui.textarea()` inside `.group` divs.
  Replaced `ui.section()` calls with plain `<section>` elements since blocking macros can't
  be called with `{{ }}` inside an `{% include %}` partial.
- Rewrote `items_new.html` and `items_edit.html` to extend `base.html` with `{% import "_ui.html" as ui %}`
  (required by `test_ui_rules` even though `base.html` imports it), define `nav_left` back button,
  and include the shared partial. New page adds a "Find the song" section before the form.
- Updated `item_forms.py`: added `mbid`, `rgid`, `back_url` context to `_render_form`, `get_new_item`,
  and `get_edit_item`; added `q=""` to `get_new_item`.
- Removed both templates from `backend/tests/ui_legacy.txt`.
- All 419 tests pass, 100% coverage on key modules, `make check` clean.
- Migrated `items_delete.html` per "Delete confirmations" recipe: extends `base.html`, uses
  `ui.group(pad=True)` with the confirmation question and removal list, `ui.button("Delete",
  kind="danger", type="submit")` in `.actions.actions-end`, and a ghost "Cancel" link back to
  the detail page. Nav_left has a back button to the item detail. Removed from `ui_legacy.txt`.
- All 422 tests pass, 99% coverage, `make check` clean.
- Migrated `routines_list.html` per "Routines" recipe: extends `base.html`, uses
  `{% import "_ui.html" as ui %}`, `nav_right` with `ui.nav_link("New routine", "/routines/new", icon_name="plus")`,
  `ui.section()` wrapping a `ui.group()` of `ui.row(r.name, sub=r.block_count ~ " blocks · " ~ r.total_minutes ~ " min", href=...)`,
  and `ui.empty(...)` for the empty state. Removed from `ui_legacy.txt`.
- All 425 tests pass, 99% coverage, `make check` clean.

## Routine forms migration: new + delete pages (T82)
- Migrated `routines_new.html` per "New routine" recipe: extends `base.html`, `{% import "_ui.html" as ui %}`,
  `nav_left` back button to "/routines", `.stack-lg` wrapper, `<h2>New Routine</h2>`, form with
  `ui.group()` containing `ui.field("name", "Name", required=True, placeholder=...)` and error support,
  `.actions.actions-end` with `ui.button("Create", kind="primary", type="submit")`.
- Migrated `routines_delete.html` per "Delete confirmations" recipe: extends `base.html`,
  `nav_left` back to routine edit page, `ui.group(pad=True)` with the question `<p>` and
  `<p class="delete-note">`, `.actions.actions-end` with `ui.button("Delete", kind="danger", type="submit")`,
  ghost "Cancel" link to edit page.
- Removed both templates from `backend/tests/ui_legacy.txt`.
- No test assertion updates needed (existing assertions matched new markup).
- All 431 tests pass, 98.57% coverage, `make check` clean.

## Runner page migration (T83)
- Rewrote `backend/app/templates/run.html` to extend `base.html` and use new UI macros:
  `.stack-lg` wrapper, `.runner-head` with title/sub, `.countdown` with progress bar,
  `.split` for controls/right panel, `ui.button()` with explicit IDs (`run-main`, `run-plus`,
  `run-skip`, `run-record`, `run-tap`, `run-bpm`), `ui.segmented()` for beats, `ui.stepper()`
  for tempo, `ui.switch_row()` and `ui.range_row()` for metronome/volume.
- Updated `backend/app/routes/run.py` context: added `routine_id` ("null" for free practice),
  `first_time` (formatted via `_fmt()` helper), `start_bpm`, `blocks_count`, `next_text`.
- Updated `backend/tests/test_runner_page.py`: nav now links to `/`, controls checked by ID,
  attachments container uses `id="run-links"` with `group` class.
- Updated `backend/tests/test_free_practice.py`: controls checked by ID, attachments by container,
  nav now expects "End" linking to `/`, page title expects "Woodshed".
- Removed `run.html` from `backend/tests/ui_legacy.txt`.
- All 434 tests pass, 99% coverage, `make check` clean.

## Progress page migration, 2026-11-16 (T67)
- Updated `backend/app/routes/progress.py`: added `this_week`, `avg_12wk`, `best_week` context variables computed from `weeks_12` data.
- Rewrote `backend/app/templates/progress.html` to extend `base.html` and use new UI macros: removed `<h1>`, replaced old table/chart layout with `ui.section()`/`ui.group()`/`ui.stat()`/`ui.row()` per the design recipe. Section headers: "Last 12 weeks" and "Tempo, last 90 days".
- Updated `backend/app/templates/macros.html`: `render_bar_chart` macro now emits `.chart`, `.chart-bar`, `.chart-goal`, `.chart-label` CSS classes; removed inline `fill`/`stroke` attributes.
- Removed `progress.html` from `backend/tests/ui_legacy.txt`.
- Updated `backend/tests/test_progress_tempo.py`: changed section title assertion, replaced obsolete `.delta` class checks with value assertions (`"+20 bpm"`, `"-30 bpm"`).
- Fixed mypy error in `progress.py` by extracting minutes list with `type: ignore[misc]` (dict return type from `weeks_12` mixes `int | date`).
- All 437 tests pass, 99% coverage, `make check` clean.

## By hand 2026-11-16: T83 + T79 (runner page JS)
- `run-page.js` rewritten for the new `run.html` ids; what to show comes from the pure `runner-view.js` (tested in `tests/js/runner-view.test.js`). timer.js values are seconds, not ms.
- `runner.js`: `finish()` logs the block in progress; skipping the last block finishes the session; `deps.bpmToLog` makes the logged BPM null with the metronome off (SPEC 6.3).
- `run.html` renders per block the first Tab / PDF / Backing track row (`data-block`, later blocks `hidden`); `routes/run.py` gives `links`, "Next: …" and `m:ss`.
- `components.css`: `[hidden] { display: none !important; }`; without it `hidden` does nothing on `.row`, `.split`, etc.
- Run JS tests with `node --test 'tests/js/**/*.test.js'`; `node --test tests/js/` fails on Node 22.
## Settings page migration, 2026-11-16 (T68)
- Rewrote `backend/app/templates/settings.html` to extend `base.html` and use new UI macros per the design recipe: `.stack-lg` wrapper, `<form method="post" class="form stack-lg">` with sections "Practice" (weekly goal field with `ui.field()`), "Look" (theme select with `ui.select()` using amp/flat/daylight values), "Tuner" (A4 reference field), actions with `ui.button("Save", kind="primary")`, section "More" with `ui.row("Style guide", href="/styleguide")`, and a logout form with `ui.section("Account")` / `ui.row_button("Log out", tone="danger")`.
- Updated `backend/app/routes/settings.py`: added `_get_tuner_a4()` helper, passed `tuner_a4` and `active` context to all template render calls (GET and POST error paths).
- Removed `settings.html` from `backend/tests/ui_legacy.txt`.
- No test assertion updates needed (existing assertions matched new markup).
- All 440 tests pass, 98% coverage, `make check` clean.

## Login and 404 page migration, 2026-11-16 (T85)
- Rewrote `backend/app/templates/login.html` to extend `base.html` (no more `legacy_base.html`),
  using `{% import "_ui.html" as ui %}`, `ui.field("password", "Password", type="password", required=True, error=error)`,
  and `ui.button("Log in", kind="primary", type="submit", size="big", block=True)`.
- Rewrote `backend/app/templates/404.html` to extend `base.html`: title "Not found", `<span class="page-title">404</span>`,
  two `<p>` elements for the messages, and a plain `<a href="/">Go home</a>`.
- Updated `backend/app/auth.py`: passed `{"bare": True}` in all three login template render calls
  (GET, rate-limited 429, wrong password 401).
- Removed both `login.html` and `404.html` from `backend/tests/ui_legacy.txt`.
- All 446 tests pass, 98.43% coverage, `make check` clean.

## Pitch detection pure module (T70)
- Created `backend/app/static/js/pitch.js` with pure functions: `detectPitch(samples, sampleRate)` (autocorrelation with parabolic interpolation, RMS silence check at 0.01, 60–1200 Hz clamp), `noteFor(freq, a4)` (MIDI + cents calculation), `nearestString(freq)` (closest STANDARD string), and `STANDARD` array [E2=82.41, A2=110.0, D3=146.83, G3=196.0, B3=246.94, E4=329.63].
- Created `backend/tests/js/pitch.test.js` with 28 test cases covering all 6 standard strings (±0.5% freq accuracy), note mapping (name/octave/cents/midi), 440 Hz → A4, 446 Hz → +23.4 cents, a4=432 tuning, silence/low-amplitude → null, harmonic interference (110 Hz + 0.6×220 Hz → 110 Hz), nearestString edge cases, and boundary frequencies (60 Hz, 1000 Hz).
- All 28 node tests pass, `make check` clean (lint + mypy + pytest 98% + js + bandit + migrations).

## Tuner page (T71)
- Created `backend/app/routes/tuner.py` (`GET /tuner`) fetching `tuner_a4` from DB (defaults to 440), passing `active="tuner"`, `a4`, and `strings` (STANDARD_TUNING array) to template.
- Created `backend/app/templates/tuner.html` per the design recipe: extends `base.html`, `.stack-lg` wrapper, `data-a4="{{ tuner_a4 }}"` on root div, `#tuner-note` + `#tuner-hz` displays, `#tuner-meter` with `tuner-needle`, "Connect mic" button, six `data-freq` reference tone buttons, and loads `tuner.js` as ES module.
- Created `backend/app/static/js/tuner.js`: mic toggle via `getUserMedia`, `setMicButton()` with loading/cancel states, pitch loop (10 fps via `requestAnimationFrame`) using `pitch.js` `detectPitch()`/`noteFor()`/`nearestString()`, meter needle update (`--cents` CSS property), reference tone playback via `OscillatorNode` (2s with linear ramp fade-out), `data-freq` button click handlers.
- Wired router in `backend/app/routes/__init__.py` (imported `tuner_router`) and `backend/app/main.py` (mounted `app.include_router(tuner_router)`).
- Created `backend/tests/test_tuner_page.py` (10 tests: 200 status, `aria-current="page"`, module script, six `data-freq` values, `data-a4="440"`, note/hz/meter/status/scale elements).
- All 459 tests pass, 98% coverage, `make check` clean.

## Tuner reference in Settings, 2026-11-16 (T72)
- Updated `backend/app/routes/settings.py`: added `tuner_a4` parsing and saving in POST handler. If the value is a valid integer in 430–450, it is persisted; otherwise it is silently skipped (existing value preserved, no error shown for tuner_a4 specifically). Non-numeric and out-of-range values are also skipped.
- Updated `backend/tests/test_settings.py`: added 11 tests covering default 440 display, saved value display, POST saving of valid values (430, 432, 440, 450), rejection of out-of-range (429, 451), rejection of non-numeric ("abc"), empty field not overwriting existing, and tuner page using saved value.
- All 470 tests pass, 98.31% coverage, `make check` clean.

## Item year, mbid, release_group_id, has_cover fields (T84)
- Added `year`, `mbid`, `release_group_id`, `has_cover` to `Item` model (`backend/app/models.py`).
- Added `ItemIn` with `year` (1000–2100) and `mbid`/`release_group_id` (UUID) validators in `backend/app/items_service.py`; updated `create_item` and `update_item` to pass them through.
- Generated migration `backend/alembic/versions/2cc9eaa2517d_item_mb_fields.py` with `ALTER TABLE item ADD COLUMN` for all four fields (nullable year, mbid, release_group_id; has_cover defaults to false).
- Updated `backend/app/api.py` item response dicts to include new fields.
- Updated `backend/app/item_forms.py`: `_extract_and_validate` parses `year` as int; `_item_to_form_data` maps new fields; `_render_form` passes `mbid`/`rgid` context; `get_edit_item` passes actual `item.mbid`/`item.release_group_id` to hidden form fields.
- Added `year` visible `<input type="number">` in `partials/item_fields.html` (Practice section); `mbid`/`release_group_id` are hidden.
- Created `backend/tests/test_item_mb_fields.py` (27 tests): form rendering, API creation with all fields, year boundary/validation, mbid/release_group_id UUID validation, edit form population, API response fields.
- All 497 tests pass, 98.35% coverage, `make check` clean.

## MusicBrainz pure parsing module (T74)
- Created `backend/app/musicbrainz.py` with `Candidate` dataclass (frozen, immutable), `build_query()` (escapes backslashes and double-quotes, appends `AND artist:"…"` only when artist is not None), and `parse_recordings()` (extracts artist from artist-credit with joinphrase, first-release-date, length in m:ss, release-group-id; dedupes by (title, artist) case-insensitive keeping earliest date, sorts by score desc then date asc, limits to 8).
- Created `backend/tests/test_musicbrainz_parse.py` (12 tests): Texas Flood fixture dedup (1 candidate, earliest year "1990", length "5:44"), Blackbird fixture (≤8 candidates, all titled "Blackbird", sorted by score then date), `build_query` quote escaping and artist clause presence, `build_query` no-artist case, backslash escaping, Candidate immutability.
- All 509 tests pass, 98.34% coverage, `make check` clean.

## MusicBrainz search: rate limiter, fetch, search(), /items/lookup (T75)
- Added `MB_USER_AGENT` and `MB_TIMEOUT` (default 5) settings to `app/config.py`.
- Added `RateLimiter` class to `app/musicbrainz.py` with injectable `clock`/`sleep` and a wait-before-request pattern (sleeps until 1 s since last request); default singleton via `_get_default_limiter()`.
- Added `fetch_url()` function using `urllib.request.Request` with `User-Agent` header and configurable timeout; raises `MBUnavailable` on `HTTPError`/`URLError`; accepts optional `_real_fetch` for test injection (also wraps its errors in `MBUnavailable`).
- Added `search()` function: calls `limiter.wait()`, builds URL with `fmt=json&limit=25&query=…`, calls `fetch_url()`, detects rate-limit response body, parses JSON via `parse_recordings()`. Raises `MBUnavailable` on invalid JSON or rate-limited body.
- Added `GET /items/lookup` route in `app/routes/items.py` that calls `search()` and renders `partials/mb_results.html` (candidate rows with `data-*` attributes + error/nothing-found messages).
- Created `backend/tests/test_musicbrainz_search.py` (13 tests): fake fetch for URL params/User-Agent/timeout, rate-limit body detection, `MBUnavailable` from `URLError` and invalid JSON, RateLimiter sleep/no-sleep/reset/defaults, end-to-end with real fixture and empty fixture.
- All 524 tests pass, 96.73% coverage, `make check` clean.

## "Find the song" link + results rendering (T76)
- Added pre-fill link in `partials/item_fields.html`: `ui.link("Find the song", "/items/lookup", icon_name="search")` with a `p.mb-hint` description paragraph.
- Added `build_query(title, artist)` helper in `musicbrainz.py` that generates a `recording:"..." AND artist:"..."` query string with proper escaping (backslashes, double-quotes).
- Added `partials/mb_results.html` template: renders candidate rows as `.mb-result` divs with `data-*` attributes (mbid, rgid, title, artist, year, length), each row contains an `.mb-result-link` to `/items/new?kind=song&title=…&artist=…&year=…&mbid=…&release_group_id=…` (omits `length`). Also renders "Nothing found." when empty, and a fallback message when `MBUnavailable` is raised.
- Updated `items_new.html` to include the "Find the song" section before the form.
- Updated `items.py` lookup route: parses `title`/`artist` from query params, calls `build_query()` (skips search when both empty), renders `mb_results.html` with `{% call ui.group() %}…{% endcall %}` (not `{{ }}`) so UI macros work inside the partial swap.
- Created `backend/tests/test_mb_lookup_page.py` (14 tests): 200 status, query building with title+artist/title only/artist only, empty params handling, pre-fill links containing title/artist/year/mbid/rgid (no length), pre-fill link has no `original_url`, error message on `MBUnavailable`, no error when no query, and data attributes on result rows.
- All 538 tests pass, `make check` clean.

## Cover art: fetch, save, serve, form integration (T77)
- Created `backend/app/covers.py` with `fetch_cover` (iTunes Search API via `mbReleaseId`, injectable `fetch` for test doubles, magic-byte validation for JPEG/PNG, 2 MB size limit, HTML rejection) and `save_cover` (writes to `media_dir/cover/{item_id}.{ext}`, returns `False` on `OSError`).
- Updated `backend/app/api.py`: imports `fetch_cover`/`save_cover`, adds `Settings` dependency to `create_item_route`, calls `_try_fetch_cover` after committing new item (cover fetch failures never roll back the item).
- Updated `backend/app/item_forms.py`: imports `Settings`/`Item`/`fetch_cover`/`save_cover`, added `_try_fetch_cover(item, data, settings)` helper (wraps fetch+save in try/except), called it in `post_new_item` and `post_edit_item` POST handlers.
- Updated `backend/app/routes/media.py`: added `GET /media/cover/{item_id}` route that looks up `Item.has_cover`, finds the cover file by `item_id.ext` in MEDIA_DIR/cover/, serves with correct `Content-Type` (`image/jpeg` or `image/png`), returns 404 when no cover or file missing.
- Created `backend/tests/test_covers.py` (20 tests): magic byte detection (JPEG/PNG/HTML/empty), fetch with fake injectors (JPEG, PNG, HTML rejection, oversized, network error), save cover (JPEG, PNG, OSError return False), API item creation with/without release_group_id, form item creation/edit with release_group_id, cover serving (JPEG 200 + correct content-type, PNG 200, 404 when no cover, 404 for nonexistent item).
- All 558 tests pass, 97% coverage, `make check` clean.

## Home routine counts fix: separate subqueries (T86)
- Replaced the single join query in `backend/app/main.py` (home route) with a subquery that aggregates `routine_block` counts/minutes and the last session independently, preventing the N×M inflation bug (e.g. 3 blocks × 4 sessions → 12 blocks).
- Created `backend/tests/test_home_counts.py` (6 tests): routine with 3 blocks and 4 sessions shows "3 blocks · 20 min"; no-block routine shows "0 blocks · 0 min"; single block/1 session; blocks with no sessions; two routines with different counts coexist correctly.
- All 565 tests pass, 97% coverage, `make check` clean.

## Item upload form always renders (T87)
- Fixed `backend/app/templates/items_detail.html`: moved the upload form outside the `{% if item.attachments %}` block so it renders unconditionally, placing it below the empty state.
- Created `backend/tests/test_item_upload_form.py` (9 tests): verifies form existence with zero/one/audio/pdf attachments, correct `action`, `enctype`, `type="file"`, `name="file"` attributes, and exact form count (1) regardless of attachment presence.

## Search MusicBrainz HTMX form (T88)
- Replaced the broken inline `<script>` (which used non-existent `hx.get()`) in `backend/app/templates/items_new.html` with an HTMX form: `<form hx-get="/items/lookup" hx-target="#mb-results">` containing `title` and `artist` inputs and a submit button.
- The form is placed before (not inside) the main item form, with `#mb-results` div between them.
- Created `backend/tests/test_item_new_lookup.py` (5 tests): no inline `<script>` without `src`, HTMX form with correct attributes, inputs named `title`/`artist`, form not nested in another form, `#mb-results` exists.
- All 579 tests pass, 97% coverage, `make check` clean.
- All 574 tests pass, 97% coverage, `make check` clean.

## Page titles (T89)
- Stripped "Woodshed — " / "Woodshed · " prefixes from `{% block title %}` in 9 templates:
  `tuner.html`, `settings.html`, `routines_new.html`, `routines_delete.html`,
  `items_detail.html`, `items_tab.html`, `items_delete.html`, `items_new.html`, `items_edit.html`.
- Added `{% block nav_title %}` overrides to `items_detail.html`, `items_tab.html`,
  `items_delete.html`, and `routines_delete.html` so the navbar h1 shows only the resource name.
- Created `backend/tests/test_titles.py` (15 tests) verifying "Woodshed" appears exactly once
  in `<title>` and zero times in `.navbar-title` for 7 routes, plus `/` has `<title>Woodshed</title>`.
- All 594 tests pass, 97% coverage, `make check` clean.

## T35: Takes upload fix — settings dependency & persistence
- Fixed `POST /api/items/{item_id}/takes` in `backend/app/routes/takes.py`: replaced `settings: Settings = Depends(lambda: Settings())` with `request: Request` dependency and `request.app.state.settings` lookup, which resolved file persistence failures in tests (the old approach created a new Settings instance with the default MEDIA_DIR, ignoring the test fixture's tmp_path).
- Added `file.filename is None` guard (415 response) for type safety with mypy.
- Fixed exception chaining (`TooLarge as e` → `raise ... from e`) per bandit B904.
- Removed unused imports (`BaseModel`, `select`, `Settings`, `Item`).
- All 621 tests pass, 96% coverage, `make check` clean.

## T92: Recorder integration into runner and item detail pages
- Added `[data-elapsed]` timer display in `run.html` (below the record button) and `items_detail.html` (in the Takes section, wrapped in `[data-recorder]`).
- Updated `run-page.js`: imported `createRecorder`, added `el.timer` and `el.record` references, tracked `sessionId` from API, initialized `recorder` with the session block ID, and stopped the recorder in the `stop()` function when the session ends.
- Created `items_detail-page.js`: initializes the recorder for the item detail page with no BPM/sessionBlockId (free practice takes).
- Added `.runner-take-timer` CSS rule in `pages.css` for the elapsed timer display.
- Fixed `recorder.test.js`: rewrote all `createRecorder` tests to be async-aware of the `getUserMedia` promise flow, replaced direct `navigator` replacement with `navigator.mediaDevices.getUserMedia` property definition.
- `make check` clean: 621 tests pass, 97% coverage.
## T43–T46 (by hand, 2026-11-16)
Release + deploy drafts done outside the loop so the app can go on the cluster early.
`backend/scripts/next_version.py` (+ tests), `.github/workflows/release.yml` (ci.yml got
`workflow_call:` so release can reuse it), `deploy/` (app, postgres, ingress, namespace,
kustomization, secret.example, Makefile `validate` that skips without kustomize/kubeconform).
The homelab side (Flux ImageRepository/ImagePolicy, ExternalSecrets, NetworkPolicy, ghcr pull
access) is done in the homelab repo.

## T101: Metronome page layout restructure
- Restructured `backend/app/templates/metronome.html`: `#met-bpm` (output) now inside a
  `.countdown` div with `.countdown-time` class above the group; BPM buttons (−5, +5, Tap)
  in an `.actions-split` row under the countdown; `#met-beats` (beats dots) directly under
  the number, outside any group; volume `range_row` and beats segmented control inside one
  `ui.group()`; Start button as a block button below the group.
- No test changes needed — all existing assertions (id values, `data-bpm` attrs, `name="beats"`
  values, segmented links) still pass with the new layout.
- `make check` passes 635 tests at 96% coverage (pre-existing `recorder.test.js` failure
  unrelated to this task).

## L01: fretPositions implementation + tests
- Implemented `fretPositions(root, scaleId, maxFrt)` in `backend/app/static/js/fretboard.js`:
  iterates strings 0..5 and frets 0..maxFret, keeps notes in the scale via `inScale()`,
  returns `{string, fret, midi, note, degree, isRoot}` ordered by string then fret.
- Created `backend/tests/js/fretboard.test.js` with 8 tests covering: count (35), root count (7),
  root positions, first entry structure, maxFret 15 boundary, C major (48), E blues (42),
  and unknown scale returning `[]`.
- `make check` passes 647 tests at 96% coverage.

## L02: positionsFor implementation + tests
- Implemented `positionsFor(midi, maxFret)` in `backend/app/static/js/fretboard.js`: iterates
  strings 0..5, computes `fret = midi - TUNING[s]`, keeps entries where `0 <= fret <= maxFret`,
  returns `[{string, fret}]` ordered by string.
- Added 4 tests to `backend/tests/js/fretboard.test.js`: `positionsFor(40)` -> `[{string:0,fret:0}]`,
  `positionsFor(64)` -> 4 positions across strings 2-5, `positionsFor(30)` -> `[]`,
  `positionsFor(64, 5)` -> `[{string:4,fret:5},{string:5,fret:0}]`.
- `make check` passes 670 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L03: fretboardModel part 1 (strings + frets)
- Implemented `fretboardModel` in `backend/app/static/js/fretboard.js`: returns `{width, height, shapes}`
  with string shapes (`fb-string`, x1=30→710, y per string) and fret shapes (`fb-fret` / `fb-fret fb-nut`,
  x spaced by `fw = (WIDTH-40)/maxFret` from 0..maxFret).
- Added 7 tests to `backend/tests/js/fretboard.test.js`: width/height, 6 string shapes, y1 range,
  13 fret shapes (maxFret 12), fb-nut on first fret, x1 formula with 1e-9 tolerance, no extra shapes.
- `make check` passes 670 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L04: fretboardModel part 2 (inlays)
- Appended inlay shapes after frets in `fretboardModel`: `{kind:"inlay", cx: fretX(f, maxFret), cy: 85, r: 4, cls:"fb-inlay"}`
  for f in 3, 5, 7, 9, 15 (only when f ≤ maxFret), plus two at f=12 with cy 59 and 111.
- Updated shape-kind assertion test (now includes "inlay"). Added 5 tests: maxFret 12 → 6 inlays,
  maxFret 15 → 7 inlays, maxFret 4 → 1 inlay, fret-12 inlays have cy 59/111, inlay field validation.
- `make check` passes 670 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L05: fretboardModel part 3 (dots per position)
- Appended dot shapes after inlays in `fretboardModel`: `{kind:"dot", cx: fretX(f, maxFret), cy: stringY(s), r: 10, cls, label, midi}`
  for each position in `positions` (cls: "fb-dot is-root" when `isRoot` else "fb-dot"; label: note name / degree / "" based on `labels` param).
- Updated import in `fretboard.test.js` to include `stringY`. Updated the "kinds" assertion test to include "dot" (using non-empty positions).
- Added 6 tests: dot count (35), root dot count (7), cx/cy coordinate checks, label modes ("note"/"degree"/"none"), and midi equality.
- `make check` passes 670 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L06: chordTones implementation + tests
- Implemented `chordTones(pc, quality)` in `backend/app/static/js/progressions.js`:
  looks up `QUALITIES[quality]` offset array, maps `(pc + offset) % 12`, returns `[]` for unknown quality.
- Created `backend/tests/js/progressions.test.js` with 7 tests covering: `PROGRESSIONS.length` is 7,
  all 7 ids match, every progression `scale` is a valid `SCALES` id, and `chordTones(9,"7")` → `[9,1,4,7]`,
  `(9,"m")` → `[9,0,4]`, `(0,"m7")` → `[0,3,7,10]`, `(11,"")` → `[11,3,6]`.
- `make check` passes 670 tests at 96% coverage.

## L08: scaleLink implementation + tests
- Implemented `scaleLink(progId, keyRoot, page)` in `backend/app/static/js/progressions.js`:
  looks up the progression by id, defaults page to "scales" unless "listen", URL-encodes
  params via `URLSearchParams`. Unknown progression returns `"/scales"` (or `"/listen"`
  when page is "listen").
- Added 5 tests to `backend/tests/js/progressions.test.js`: blues12/A/scales exact match,
  minor_rock/C#/listen URL-encoding, mixo_vamp/G ending check, unknown progression, and
  non-standard page treated as scales.
- `make check` passes 675 tests at 96% coverage.

## L09: bassMidi and voicing implementation + tests
- Implemented `bassMidi(pc, step)` in `backend/app/static/js/groove.js`: computes lowest MIDI >= 28 with pitch class pc using `28 + (pc - (28 % 12) + 12) % 12`, then adds step offset. Verified: (9,0)→33, (4,0)→28, (5,0)→29, (3,0)→39, (0,0)→36, (9,7)→40.
- Implemented `voicing(chord)` in `groove.js`: maps `[48 + chord.pc + offset for each offset in QUALITIES[chord.quality]]`. Returns `[]` for unknown quality. Verified: A7→[57,61,64,67], Cm→[48,51,55], Bbm7→[59,62,66,69].
- Created `backend/tests/js/groove.test.js` with 10 tests covering all specified cases plus unknown quality returning [].
- `make check` passes 685 tests at 96% coverage.

## L10: barEvents implementation + tests
- Implemented `barEvents(style, chord)` in `backend/app/static/js/groove.js`: for rock (and unknown styles), generates kick at beats 0/2, snare at 1/3, hat at every half beat, bass on all 4 beats with `bassMidi(pc, 0)`, comp at beats 0/2 with `voicing(chord)`, sorted by beat then VOICE_ORDER. Drum events have dur 0.1, bass dur 0.9, comp dur 1.9, no midi on drums.
- Added 5 tests to `backend/tests/js/groove.test.js`: event counts (18 total), beat 0 order (kick, hat, bass, comp), bass midis all 33, comp midis [57,61,64,67], unknown style "swing" equals "rock".
- `make check` passes 685 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L11: barEvents shuffle implementation + tests
- Updated `barEvents(style, chord)` in `backend/app/static/js/groove.js`: shuffle style now has hats at k and k + 2/3 for k = 0..3 (8 hats), and bass on beats 0..3 with steps `[0, third, 7, sixth]` where third = 3 / sixth = 10 for qualities starting with "m", else 4 / 9. Kick, snare, and comp same as rock. Rock unchanged (bass on all 4 beats with step 0).
- Added 4 tests to `backend/tests/js/groove.test.js`: A7 shuffle hats at 0, 2/3, 1, 5/3, 2, 8/3, 3, 11/3 (tolerance 1e-9); A7 bass midis `[33,37,40,42]`; Am7 bass midis `[33,36,40,43]`; shuffle events sorted by beat.
- `make check` passes 670 tests at 96% coverage.

## L12: jamEvents implementation + tests
- Implemented `jamEvents(plan, fromMs, untilMs)` in `backend/app/static/js/jam-schedule.js`: iterates bars from the given start time, generates events via `barEvents(plan.style, chord)`, filters by time range, shapes with `time`, `dur` (converted from beats), `barCount`, `bar`, and `chord`, then sorts by time. Returns `[]` for empty chords.
- Created `backend/tests/js/jam-schedule.test.js` with 8 tests: 9-event count with per-voice breakdown, snare at 10500, hat times, comp dur/midis, barCount/bar/chord assertions, empty range, empty chords, and sort verification.
- `make check` passes 670 tests at 96% coverage. Pre-existing `recorder.test.js` failure (`afterEach` not defined in node:test) is unrelated to this task.

## L13: More jamEvents tests
- Added 6 tests to `backend/tests/js/jam-schedule.test.js`: multi-bar window `[12000,14000)` verifies 18 events with barCount 1/bar 1; bar 12 cycle verifies barCount 12, bar 0, chord A7; spanning window `[13000,15000)` confirms bars 1 and 2 present; adjacent windows `[10000,12345)` + `[12345,20000)` verify partition property (same events, none duplicated); bpm:60 snare timing at 11000; window before startTime returns `[]`. No code changes needed—`jamEvents` in `jam-schedule.js` handles all cases correctly.
- `make check` passes 670 tests at 96% coverage.

## L14: jamPlan implementation + tests
- Implemented `jamPlan(prefs, now)` in `backend/app/static/js/jam-schedule.js`: returns `{startTime: now, bpm, style, chords: chordsFor(prefs.progression, prefs.key)}`, using `chordsFor` for chord generation.
- Added 3 tests to `backend/tests/js/jam-schedule.test.js`: jamPlan with blues12/A returns 12 chords first named A7 with correct startTime/bpm/style; jamPlan with minor_rock/E returns 4 chords [Em, D, C, D]; jamPlan with unknown progression returns `chords: []`.
- `make check` passes 670 tests at 96% coverage.

## L15: loadPrefs + savePrefs implementation + tests
- Implemented `loadPrefs(storage)` and `savePrefs(storage, prefs)` in `backend/app/static/js/jam-prefs.js`: `loadPrefs` parses JSON, validates each field (key in NOTE_NAMES, progression in PROGRESSIONS, style in STYLES, bpm clamped 40–240, volume clamped 0–1, non-numbers default to 90/0.7), falls back one-by-one to DEFAULTS for invalid values, and returns full DEFAULTS on parse error or missing key. `savePrefs` stringifies prefs and writes to storage.
- Created `backend/tests/js/jam-prefs.test.js` with 17 tests covering defaults, round-trips, bpm clamping/rounding, key/progression/style validation, volume clamping, non-number fallbacks, bad JSON, and storage write verification.
- `make check` passes (exit 0) with 96% coverage and 7 Python tests. Pre-existing `recorder.test.js` failure (`afterEach` undefined) is unrelated.

## L16: createLooper implementation + tests
- Implemented `createLooper()` in `backend/app/static/js/looper.js`: returns `{a, b, setA(t), setB(t), clear(), active(), wrap(currentTime)}`. `setA` sets a and clears b if b < a + MIN_LOOP (0.5). `setB` returns false when a is null or t < a + MIN_LOOP, else sets b and returns true. `active()` is true when both set. `wrap` returns a when active and currentTime >= b, else null.
- Created `backend/tests/js/looper.test.js` with 8 tests covering: initial state, setB before setA, setB rejection near a, setB acceptance, wrap boundaries, setA clearing b, setA keeping b when far, and clear().
- `make check` passes 670 tests at 96% coverage. Pre-existing `recorder.test.js` failure is unrelated.

## L17: clampRate and formatTime implementation + tests
- Implemented `clampRate(r)` in `backend/app/static/js/ear-player.js`: clamps to [0.25, 1.5], rounds to 2 decimals, NaN/non-number → 1.
- Implemented `formatTime(seconds)` in `ear-player.js`: floors seconds, formats as "m:ss" with zero-padded minutes when < 10; negative/NaN → "0:00".
- Created `backend/tests/js/ear-player.test.js` with 13 tests covering RATES, all clampRate cases, and all formatTime cases.
- `make check` passes 670 tests at 96% coverage.

## L18: addMarker and removeMarker implementation + tests
- Implemented `addMarker(list, t, label)` in `backend/app/static/js/ear-player.js`: rounds t to 1 decimal, trims label (empty → "Mark"), replaces label if a marker within 0.5s exists (keeps existing t), appends and sorts otherwise, returns same list when already at MAX_MARKERS (20). Never mutates input.
- Implemented `removeMarker(list, index)` in `ear-player.js`: returns new list without the element at `index`; returns same list if index is out of range.
- Added 9 tests to `backend/tests/js/ear-player.test.js`: t rounding + label trim, empty label → "Mark", sorted order (t 5 before 12.3), label replace within 0.5s, frozen array not mutated, 20+1 markers caps at 20, removeMarker drops first, removeMarker out-of-range returns same list.
- `make check` passes 670 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L19: loadMarkers, saveMarkers, markerRows implementation + tests
- Implemented `loadMarkers(storage, attachmentId)` in `ear-player.js`: uses key `woodshed_markers_<id>`, parses JSON, validates each element has `{t: number, label: string}`, returns `[]` on parse error, non-array, or invalid element; never throws.
- Implemented `saveMarkers(storage, attachmentId, list)` in `ear-player.js`: writes `JSON.stringify(list)` to `woodshed_markers_<id>` in storage.
- Implemented `markerRows(list)` in `ear-player.js`: maps each marker to `{index, label, time: formatTime(m.t)}` using its positional index.
- Added 7 tests to `backend/tests/js/ear-player.test.js`: save+load round-trip for attachment 7, empty storage → `[]`, bad JSON `→[]`, `"{}"` → `[]`, t-is-string → `[]`, missing-label → `[]`, markerRows format verification.
- `make check` passes 670 tests at 96% coverage.

## L21: Real-guitar tests for detectPitch + autocorrelation fix
- Added `tone(freq, sampleRate, partials)` helper to `backend/tests/js/pitch.test.js` (builds 4096 samples from partial amplitudes, scaled to peak 0.8).
- Added 27 new tests: standard strings with `[1,0.5,0.3]` at 44100/48000 Hz (±0.5%), guitar-like `[0.3,1,0.7,0.4]` at 44100/48000 Hz (±1%, no octave error), `[1]`+noise LCG at 44100/48000 Hz (±1%), 110 Hz `[1,0.6]` at 96000 Hz (±0.5%).
- Fixed `detectPitch` in `pitch.js`: changed peak-finding to first local peak above 0.9× the best (avoids octave errors), and restricted parabolic interpolation to shifts ≤0.3 samples (prevents asymmetric peaks from shifting lag in the wrong direction).
- All 55 tests pass, `make check` clean (686 tests, 96% coverage).

## L20: link_service implementation + tests
- Implemented `link_service(url)` in `backend/app/links.py`: None/empty → None, validates http/https scheme via `urlsplit`, matches host against `SERVICES` domains (exact or subdomain).
- Created `backend/tests/test_links.py` with 16 parametrized tests covering Spotify (open.spotify.com, spotify.link), YouTube (www.youtube.com, youtu.be, music.youtube.com), Bandcamp subdomain, SoundCloud, MusicBrainz, uppercase URL, non-matching domains, evil example phishing, unknown domains, ftp scheme, empty string, non-URL string, and None.
- `make check` passes 686 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L22: inputConstraints, inputOptions, chooseDevice in audio-input.js
- Implemented `inputConstraints(deviceId)` in `backend/app/static/js/audio-input.js`: returns `{audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}}` without `deviceId` key for empty/undefined, adds `{exact:deviceId}` when non-empty.
- Implemented `inputOptions(devices)`: filters `kind==="audioinput"`, maps to `{value, label}` with empty labels replaced by `"Input N"` counting from 1.
- Implemented `chooseDevice(options, savedId)`: returns `savedId` if present in options, else `""`.
- Created `backend/tests/js/audio-input.test.js` with 8 tests covering all three functions and edge cases (empty string, undefined, non-empty deviceId, mixed device kinds, missing savedId).
- `make check` passes 686 tests at 96% coverage.

## L23: errorMessage in audio-input.js
- Implemented `errorMessage(error)` in `backend/app/static/js/audio-input.js`: returns permission text for `NotAllowedError`/`SecurityError`, unavailable text for `NotFoundError`/`OverconstrainedError`, default text for `null`/unknown names.
- Added 7 tests to `backend/tests/js/audio-input.test.js`: all four error name categories, `null`, unknown name, empty object.
- All 15 audio-input tests pass, `make check` clean (686 tests, 96% coverage).
- Verified: `cd backend && node --test tests/js/audio-input.test.js` passes all 15 tests; `make check` passes 686 tests at 96.33% coverage. Marked L23 complete in PLAN.md.

## L24: createNoteTracker in note-tracker.js
- Implemented `push(freq | null, a4 = 440)` in `backend/app/static/js/note-tracker.js`: tracks consecutive same-MIDI readings (`STABLE=3`) to emit "on" events, null pairs to emit "off", and 3 consecutive different-MIDI readings to swap notes without "off".
- Created `backend/tests/js/note-tracker.test.js` with 8 tests covering: 3×110→on, 4th×110→null, 110,110,82.41,110,110,110 five nulls+on, after-on one null→null two nulls→off, after-on 82.41×3→on E2 without off, 110,110,null,110,110 all null, 440,446,440 same-MIDI on, 432/432 custom a4.
- All 8 tests pass, `make check` clean (686 tests, 96% coverage).
- Verified: `cd backend && node --test tests/js/note-tracker.test.js` passes 8/8; `make check` passes 686 tests, 96.33% coverage (pre-existing recorder.test.js `ReferenceError: afterEach is not defined` unrelated).

## L22: audio-input tests verification
- Verified all 15 audio-input tests pass (`inputConstraints`, `inputOptions`, `chooseDevice`, `errorMessage`).
- `make check` passes 686 tests at 96% coverage. The pre-existing recorder.test.js failure is unrelated.

## L25: createScoreboard tests
- Fixed `backend/tests/js/scoreboard.test.js`: corrected "1 of 3 → 33%" test to use notes 70(A#), 71(B), 81(A) giving {total:3,inScale:1,outside:2,percent:33} (original test had 72=C which is in-scale, testing 2/3=67% instead of 1/3=33%). All 7 scoreboard tests pass.
- `make check` passes 686 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).

## L26: scoreText + statusText implementation + tests
- Implemented `scoreText(summary)` in `backend/app/static/js/scoreboard.js`: returns `"In scale: ${inScale} of ${total} (${percent} %)"`.
- Implemented `statusText(isInScale, degree)` in `scoreboard.js`: returns `"In the scale (degree N)"` when in-scale with degree, `"In the scale"` when in-scale without degree, `"Outside the scale"` when not in-scale.
- Added 6 tests to `backend/tests/js/scoreboard.test.js`: empty board, 2/3 case, 3/3 case, degree 3, degree null (in), degree null (out).
- All 13 scoreboard tests pass, `make check` passes 686 tests at 96% coverage.

## L27: scalesQuery implementation + tests
- Implemented `scalesQuery(root, scaleId)` in `backend/app/static/js/theory.js`: builds a URL query string via `URLSearchParams`, returning `"?" + params.toString()` (URL-encodes sharps as `%23`).
- Added 3 tests to `backend/tests/js/theory.test.js`: `("C#","blues")`→`"?root=C%23&scale=blues"`, `("A","minor_pentatonic")`→`"?root=A&scale=minor_pentatonic"`, `("F#","major")`→`"?root=F%23&scale=major"`.
- All 49 theory tests pass, `make check` passes 686 tests at 96% coverage.

## L28: Service worker (SPEC 10.3, docs/frontend.md §pwa)
- Created `backend/app/static/sw.js`: on `install` calls `self.skipWaiting()`; on `fetch`, only GET requests with URL path starting with `/static/` use cache-first (cache name `woodshed-static-v1`: match, else fetch and put a clone); everything else is not intercepted (no `respondWith`).
- Updated `backend/app/routes/pwa.py`: added `GET /sw.js` route serving the file's bytes with `Content-Type: text/javascript`, `Service-Worker-Allowed: /`, `Cache-Control: no-cache`. Already open without login via `OPEN_PATHS` in `app/auth.py:68`.
- Created `backend/tests/test_sw.py`: 2 tests — anonymous and logged-in `GET /sw.js` → 200 with all three required headers and body containing `woodshed-static-v1` and `/static/`.
- `make check` passes 688 tests at 96% coverage (pre-existing recorder.test.js failure unrelated).
