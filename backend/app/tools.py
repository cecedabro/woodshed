"""Shared data for the Tools pages (SPEC 15, docs/backend.md §tools)."""

ROOTS: list[str] = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Same ids, names and order as SCALES in static/js/theory.js.
SCALES: list[tuple[str, str]] = [
    ("major", "Major"),
    ("minor", "Natural minor"),
    ("major_pentatonic", "Major pentatonic"),
    ("minor_pentatonic", "Minor pentatonic"),
    ("blues", "Blues"),
    ("dorian", "Dorian"),
    ("mixolydian", "Mixolydian"),
    ("phrygian", "Phrygian"),
    ("lydian", "Lydian"),
    ("harmonic_minor", "Harmonic minor"),
]

# The pages in the Tools segmented control; a tool page is added here when it exists.
TOOLS: list[tuple[str, str]] = [
    ("/tuner", "Tuner"),
    ("/metronome", "Metronome"),
    ("/scales", "Scales"),
    ("/jam", "Jam"),
    ("/listen", "Listen"),
]

# Same steps as SCALES in static/js/theory.js.
SCALE_STEPS: dict[str, list[int]] = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "major_pentatonic": [0, 2, 4, 7, 9],
    "minor_pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
}

# Same ids, names and order as PROGRESSIONS in static/js/progressions.js.
PROGRESSIONS: list[tuple[str, str]] = [
    ("blues12", "12-bar blues"),
    ("minor_blues", "Minor blues"),
    ("minor_vamp", "Minor vamp"),
    ("rock_145", "Rock I – IV – V"),
    ("minor_rock", "Minor rock i – ♭VII – ♭VI – ♭VII"),
    ("mixo_vamp", "Mixolydian I – ♭VII – IV"),
    ("one_chord", "One-chord groove"),
]

JAM_STYLES: list[tuple[str, str]] = [("shuffle", "Shuffle"), ("rock", "Rock")]

# Same values as RATES in static/js/ear-player.js.
EAR_RATES: list[float] = [0.5, 0.6, 0.7, 0.8, 0.9, 1]

DEFAULT_ROOT = "A"
DEFAULT_SCALE = "minor_pentatonic"


def parse_scale_params(root: str | None, scale: str | None) -> tuple[str, str]:
    """Validate a root and scale from the query string, falling back per SPEC 15.2."""
    scale_ids = {scale_id for scale_id, _ in SCALES}
    return (
        root if root in ROOTS else DEFAULT_ROOT,
        scale if scale in scale_ids else DEFAULT_SCALE,
    )


def scale_notes(root: str, scale_id: str) -> list[str]:
    """Note names of a scale, like scaleNotes in theory.js; unknown root or scale -> []."""
    if root not in ROOTS or scale_id not in SCALE_STEPS:
        return []
    start = ROOTS.index(root)
    return [ROOTS[(start + step) % 12] for step in SCALE_STEPS[scale_id]]
