"""The shared shapes of the library contract, version 1: one answer to a question (contract parts 5 and 10). A pure part."""

from . import __version__

TOKEN = "eval"
ANSWER = "library-answer/1"
DESCRIBE = "library-describe/1"
CATALOGUE = "library-catalogue/1"
CONTRACT = 1
ERRORS = {"unknown-id": 2, "unknown-section": 2, "unknown-platform": 2, "unknown-argument": 2, "bad-input": 2,
          "rejected": 1, "incomplete": 3, "not-built": 1, "too-large": 1, "rate-limited": 1, "internal": 1}


def _plain(value):
    if isinstance(value, str):
        return "".join(" " if c != "\n" and (ord(c) < 32 or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000) else c for c in value)
    if isinstance(value, dict):
        return {_plain(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _envelope(command, ok, notes):
    return {"schema": ANSWER, "library": TOKEN, "version": __version__, "command": command, "ok": ok, "private": False,
            "trust": None, "notes": _plain(list(notes)), "cut": False}


def trust(status="none", scope=None, line=""):
    return {"status": status, "scope": scope, "line": line}


def answer(command, data, notes=()):
    return {**_envelope(command, True, notes), "trust": trust(line="reference content of EVAL: its words and rules"),
            "data": _plain(data)}


def failure(command, code, message, problems=(), nearest=(), notes=()):
    if code not in ERRORS:
        raise ValueError(f"no error code {code!r}")
    error = _plain({"code": code, "message": message, "problems": list(problems), "nearest": list(nearest)})
    return {**_envelope(command, False, notes), "error": error}


def exit_of(document, incomplete=False):
    if document.get("ok") is False:
        return ERRORS[document["error"]["code"]]
    return 3 if incomplete else 0
