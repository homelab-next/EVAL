"""EVAL's reference content as the family reads it: its words and rules, as a catalogue and as answers (`get`, `list`, `gaps`).
Everything else EVAL holds is case work and is never served."""

from . import __version__, contract, scoring
from .spine.canon import sha256

TOKEN = contract.TOKEN


def entries():
    """The reference items: one per word of each kind of row and one per rule."""
    out = []
    for kind in scoring.KINDS:
        for word, means in scoring.WORDS[kind]:
            ident = scoring.word_id(kind, word)
            out.append({"id": ident, "kind": "word", "title": f"{word}: {means}", "for": kind, "word": word, "means": means})
    for ident, text in scoring.RULES:
        out.append({"id": ident, "kind": "rule", "title": text, "text": text})
    for row in out:
        row["sha256"] = sha256({k: v for k, v in row.items() if k != "sha256"})
    return out


def catalogue():
    items = [{"id": e["id"], "kind": e["kind"], "title": e["title"], "sections": [], "status": None, "sha256": e["sha256"]}
             for e in entries()]
    found = {"schema": contract.CATALOGUE, "library": TOKEN, "version": __version__, "items": items,
             "vocab": {"scoring": scoring.VERSION}}
    found["content_sha256"] = sha256({k: v for k, v in found.items() if k not in ("content_sha256", "taken")})
    return found


def get(ident):
    for e in entries():
        if e["id"] == ident:
            return e
    return None


def listing(kind=None, query=None):
    rows = [e for e in entries() if (kind is None or e["kind"] == kind) and (not query or query.casefold() in e["title"].casefold())]
    return {"items": rows, "total": len(rows), "more": 0}
