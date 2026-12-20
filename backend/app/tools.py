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
]

DEFAULT_ROOT = "A"
DEFAULT_SCALE = "minor_pentatonic"


def parse_scale_params(root: str | None, scale: str | None) -> tuple[str, str]:
    """Validate a root and scale from the query string, falling back per SPEC 15.2."""
    scale_ids = {scale_id for scale_id, _ in SCALES}
    return (
        root if root in ROOTS else DEFAULT_ROOT,
        scale if scale in scale_ids else DEFAULT_SCALE,
    )
