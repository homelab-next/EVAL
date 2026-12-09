"""The scoring words and rules, read from the shipped data (evallib/data/scoring.toml). The words and rules are EVAL's reference
content; nothing else here scores anything."""

import tomllib
from pathlib import Path

from .spine.canon import sha256

_DATA = tomllib.loads((Path(__file__).resolve().parent / "data" / "scoring.toml").read_text(encoding="utf-8"))
VERSION = _DATA["version"]
KINDS = ("item", "measure", "objective", "intent")
WORDS = {kind: tuple((w["word"], w["means"]) for w in _DATA["word"] if w["for"] == kind) for kind in KINDS}
RULES = tuple((r["id"], r["text"]) for r in _DATA["rule"])
SHA256 = sha256(_DATA)


def words(kind):
    """The allowed words for a kind of row: 'item', 'measure' or 'objective'."""
    return tuple(word for word, _ in WORDS[kind])


def word_id(kind, word):
    """The ID of a word of the legend. The registry's shape for EVAL's words is `WORD-(item|measure|objective)-[a-z-]+`: an intent word is a
    word about an item, so it is `WORD-item-intent-<the word, spaces as hyphens>`."""
    slug = word.replace(" ", "-")
    return f"WORD-item-intent-{slug}" if kind == "intent" else f"WORD-{kind}-{slug}"


# a ledger row of kind `row` is scored with the item words, `measure-row` with the measure words, `objective` with its own
ROW_KIND_WORDS = {"row": "item", "measure-row": "measure", "objective": "objective"}
