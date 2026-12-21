# Woodshed

A self-hosted guitar practice organiser. It gives your practice structure and keeps the log.
Routines of timed blocks with a built-in metronome that move on by
themselves, a library of songs and exercises with your own tabs (Guitar Pro / MusicXML via
alphaTab, PDF) and backing tracks, tempo progress per piece, recorded takes to compare, and a
weekly goal. No streaks. Plus tools to practise with: scales on a fretboard, backing tracks to
improvise over, a by-ear player and a page that listens to your audio interface.

Runs on a k3s homelab as a home-screen web app (`https://guitar.home.cedricschippers.dev`).

Built incrementally by a local coding agent. If you are that agent, start with `AGENTS.md`.
If you are a human: requirements are in `SPEC.md`, the task list in `PLAN.md`.

## Quick start (human)
```bash
make setup && make check
```
Try the production image locally: [docs/docker-local.md](docs/docker-local.md).

## Using it
- `/` Home: this week's goal and a start button per routine.
- `/library`: songs and exercises; each item has its tabs, PDFs, backing tracks, takes and tempo history.
- `/routines`: timed blocks; `/run/<id>` plays a routine with the metronome and moves on by itself.
- `/progress`: minutes per week and tempo per piece. `/settings`: weekly goal, tuner A4, theme.

## Tools
- `/tuner`: chromatic tuner from the mic or interface, plus reference tones.
- `/metronome`: tap tempo, accents, volume.
- `/scales`: any root and scale on the fretboard, labelled by note or degree.
- `/jam`: backing tracks (blues, rock, modal vamps) in any key and tempo, with the scale to play.
- `/listen`: play single notes through your audio interface; the fretboard lights up and counts
  how many were in the scale. Chrome or Safari; pick the interface in the Input list.
- `/items/<id>/ear/<file>` (Practise by ear, under each audio file): slow down without changing the
  pitch, A–B loop, markers. A Spotify/YouTube link on an item gets an "Open in …" button.

## Developing
`make dev` runs the app with reload against a local Postgres; `make check` runs every check CI runs.

## Deploying
Every merge to `main` runs `.github/workflows/release.yml`: the checks, a new `vX.Y.Z` tag
(`[minor]`/`[major]` in the commit message bump more; `[skip release]` skips) and an image on GHCR.
Flux picks up the new tag and rolls it out (`deploy/`, details in
[docs/deployment.md](docs/deployment.md)). The app needs `DATABASE_URL`, `APP_PASSWORD` and
`SESSION_SECRET` from the `woodshed-app` Secret; `MEDIA_DIR` defaults to `/data/media`.

## Licence
MIT (see `LICENSE`). Vendored: alphaTab (MPL-2.0), htmx (0BSD), Bravura font (OFL).
