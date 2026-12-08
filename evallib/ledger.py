"""The blank ledger of a guide (`eval-ledger/1`, TOML) and the check of a filled one.

The check is of FORM only. It never says a score is wrong; it says whether the ledger is complete, whether each score is a word the
guide allows, whether the reasons the rules ask for are there, and whether nothing was dropped, added without the mark or edited
in place. A correction is a new row that names the old one (`replaces`).
"""

import json
import re
from pathlib import Path

from . import scoring
from .spine import phasedoc, records
from .spine.text import HEX, TOKEN as PLAIN_TOKEN, is_one_line, is_time

SCHEMA = "eval-ledger/1"
TOP_KEYS = {"schema", "guide", "by", "made_at", "row", "objective"}
ROW_KEYS = {"row", "kind", "library", "item", "item_sha256", "score", "reason", "evidence", "key", "replaces", "unplanned"}
OBJECTIVE_KEYS = {"row", "kind", "library", "item", "item_sha256", "score", "reason", "read", "key", "replaces", "unplanned"}
NEEDS_REASON = ("not-applicable", "done-differently", "partly")
SCORED = {"row": "item", "measure-row": "measure", "objective": "objective"}
LEDGER_PREFIX = "LEDGER"


def file_name(made_at):
    """`LEDGER_<YYYYMMDDTHHMMSSZ>.toml`. ValueError for a time that is not one."""
    if not is_time(made_at):
        raise ValueError("--made-at must be a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
    return f"{LEDGER_PREFIX}_{made_at.replace('-', '').replace(':', '')}.toml"


def write(folder, made_at, text):
    """Write the blank ledger into `folder` and return its NAME. A file that exists is never written over (FileExistsError)."""
    name = file_name(made_at)
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError("the folder does not exist")
    with open(folder / name, "xb") as handle:
        handle.write(text.encode("utf-8"))
    return name


def allowed(kind):
    """The words a row of this kind may carry: its own, and `unknown`."""
    own = scoring.words(SCORED[kind])
    return own if "unknown" in own else (*own, "unknown")


def guide_rows(data):
    """The rows of a guide that a ledger must score: [{row, kind, library, item, item_sha256}], in the guide's order. A retired
    row is not one."""
    out = []
    for item in data.get("items", []):
        if item.get("kind") in SCORED and item.get("state") == "current":
            parts = item["id"].split("-", 2)
            rest = item.get("rests_on") or [{}]
            out.append({"row": item["id"], "kind": item["kind"], "library": parts[1] if len(parts) > 2 else "",
                        "item": rest[0].get("id", "") if item["kind"] == "row" else (parts[2] if len(parts) > 2 else ""),
                        "item_sha256": item["sha256"]})
    return out


def _s(value):
    return json.dumps(str(value), ensure_ascii=True)


def blank(data, made_at=None):
    """The blank ledger of a guide, as the TOML a person or an agent fills."""
    rows = guide_rows(data)
    words = "; ".join(f"{label}: {', '.join(allowed(kind))}" for label, kind in
                      (("item rows", "row"), ("measure rows", "measure-row"), ("objectives", "objective")))
    out = [f"# {SCHEMA}: the blank ledger of one guide. Fill every `score` (write unknown, never leave it blank), give a one-line",
           "# `reason` where the rules ask for one, name the `evidence` relied on, and say who scored and when.",
           f"# Allowed words. {words}.",
           "# `eval check LEDGER GUIDE` checks the form only; it never says a score is right.",
           f"schema = {_s(SCHEMA)}",
           f"guide = {_s(data.get('sha256', ''))}   # the data hash of the guide this was made from",
           'by = "person:"   # who scored: person:, model: or persona:, then a name',
           f"made_at = {_s(made_at or '')}   # when it was scored, UTC, YYYY-MM-DDTHH:MM:SSZ"]
    for r in rows:
        objective = r["kind"] == "objective"
        head = [f"[[{'objective' if objective else 'row'}]]", f"row = {_s(r['row'])}"]
        if not objective:
            head.append(f"kind = {_s(r['kind'])}")
        head += [f"library = {_s(r['library'])}", f"item = {_s(r['item'])}", f"item_sha256 = {_s(r['item_sha256'])}", 'score = ""',
                 'reason = ""   # one line, if you wish' if objective else 'reason = ""   # one line; required for ' + ", ".join(NEEDS_REASON),
                 "read = []   # the ROW ids you read before scoring this objective" if objective
                 else "evidence = []   # hashes and name:place locators only"]
        out += ["", *head]
    out += ["", "# A row that no plan asked for is added like this, marked unplanned. It is a record, not a fault:",
            "# [[row]]", '# row = "UNPLANNED-1"', '# kind = "row"', "# unplanned = true", '# library = ""', '# item = ""',
            '# item_sha256 = ""', '# score = "done"', '# reason = "what was done"', "# evidence = []",
            "", "# A correction is a new row that names the old one, never an edit:",
            "# [[row]]", '# row = "<the same row id>"', '# key = "<a new, unique key>"', '# replaces = "<the key of the row it replaces>"']
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- the check

def _evidence_ok(entry):
    return isinstance(entry, str) and bool(HEX.fullmatch(entry) or records.LOCATOR.fullmatch(entry)) \
        and not phasedoc._PATH.search(entry) and not re.search(r":[/~\\]", entry)


def _rows(ledger):
    rows = []
    for table in ("row", "objective"):
        held = ledger.get(table, [])
        for entry in held if isinstance(held, list) else []:
            if isinstance(entry, dict):
                rows.append((table, entry))
    return rows


def check(ledger, guide=None, earlier=None):
    """(problems, notes) of a parsed ledger (a table). `guide`: the guide's data, for completeness. `earlier`: an earlier version of
    this same ledger (a table), to show that nothing was edited or dropped. Form only."""
    problems, notes = [], []
    if not isinstance(ledger, dict):
        return ["the ledger is not a table"], notes
    if ledger.get("schema") != SCHEMA:
        problems.append(f"schema is {SCHEMA}")
    problems += [f"the key {k!r} is not one a ledger has" for k in sorted(ledger, key=str) if k not in TOP_KEYS]
    if not (isinstance(ledger.get("guide"), str) and HEX.fullmatch(ledger["guide"])):
        problems.append("guide is the data hash of the guide the ledger was made from: 64 hex digits")
    if not (isinstance(ledger.get("by"), str) and records.PRINCIPAL.fullmatch(ledger["by"])):
        problems.append("by is a principal: person:, model: or persona: and a name")
    if not is_time(ledger.get("made_at")):
        problems.append("made_at is a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
    for table in ("row", "objective"):
        if table in ledger and not (isinstance(ledger[table], list) and all(isinstance(r, dict) for r in ledger[table])):
            problems.append(f"{table} is a list of tables ([[{table}]])")
            return problems, notes
    rows = _rows(ledger)
    keys, row_ids = {}, set()
    for table, entry in rows:
        name = entry.get("row") if isinstance(entry.get("row"), str) else "(a row with no id)"
        label = f"row {name}"
        valid = ROW_KEYS if table == "row" else OBJECTIVE_KEYS
        problems += [f"{label}: the key {k!r} is not one a ledger row has" for k in sorted(entry, key=str) if k not in valid]
        if not (isinstance(entry.get("row"), str) and PLAIN_TOKEN.fullmatch(entry["row"])):
            problems.append(f"{label}: row is the guide's item ID, a plain token")
            continue
        key = entry.get("key", entry["row"])
        if not (isinstance(key, str) and PLAIN_TOKEN.fullmatch(key)):
            problems.append(f"{label}: key is a plain token")
        elif key in keys:
            problems.append(f"{label}: the key {key} is used twice: a correction is a new row with a new key and `replaces`")
        else:
            keys[key] = (table, entry)
        row_ids.add(entry["row"])
        kind = "objective" if table == "objective" else entry.get("kind", "row")
        if kind not in SCORED:
            problems.append(f"{label}: kind is row or measure-row")
            continue
        score = entry.get("score")
        if not isinstance(score, str) or not score.strip():
            problems.append(f"{label}: the score is blank: write unknown if nothing shows either way")
        elif score not in allowed(kind):
            problems.append(f"{label}: {score!r} is not a word for a {kind}: {', '.join(allowed(kind))}")
        reason = entry.get("reason", "")
        if score in NEEDS_REASON and kind != "objective" and not (isinstance(reason, str) and reason.strip()):
            problems.append(f"{label}: {score} needs a one-line reason")
        if "reason" in entry and not (isinstance(reason, str) and (not reason or is_one_line(reason))):
            problems.append(f"{label}: the reason is one line of at most 400 characters")
        if "unplanned" in entry and not isinstance(entry["unplanned"], bool):
            problems.append(f"{label}: unplanned is true or false")
        if entry.get("unplanned") is True and not (isinstance(reason, str) and reason.strip()):
            problems.append(f"{label}: an unplanned row says in one line what was done")
        if table == "row":
            evidence = entry.get("evidence", [])
            if not isinstance(evidence, list) or not all(_evidence_ok(e) for e in evidence):
                problems.append(f"{label}: evidence is a list of hashes and name:place locators, nothing else")
        else:
            read = entry.get("read")
            if not (isinstance(read, list) and read and all(isinstance(r, str) for r in read)):
                problems.append(f"{label}: an objective lists the rows read: read = [\"ROW-...\"]")
        for field in ("library", "item", "item_sha256"):
            if field in entry and not isinstance(entry[field], str):
                problems.append(f"{label}: {field} is a text")
    # a correction names the old row, in this ledger
    replaced = set()
    for key, (_, entry) in keys.items():
        if "replaces" in entry:
            target = entry["replaces"]
            if target not in keys:
                problems.append(f"row {entry.get('row')}: replaces names {target!r}, which is no row's key here")
            elif keys[target][1].get("row") != entry.get("row"):
                problems.append(f"row {entry.get('row')}: replaces names a row of another guide row")
            elif target == key:
                problems.append(f"row {entry.get('row')}: a row cannot replace itself")
            else:
                replaced.add(target)
    live = {}
    for key, (_, entry) in keys.items():
        if key not in replaced and isinstance(entry.get("row"), str):
            live.setdefault(entry["row"], []).append(key)
    for row, found in sorted(live.items()):
        if len(found) > 1:
            problems.append(f"row {row} is scored {len(found)} times: a correction is a new row that names the old one (replaces)")
    wanted = {r["row"]: r for r in guide_rows(guide)} if guide else {}
    for table, entry in rows:
        if table == "objective" and isinstance(entry.get("read"), list):
            for name in entry["read"]:
                known = name in {i for t, e in rows if t == "row" for i in [e.get("row")]} or \
                    (name in wanted and wanted[name]["kind"] != "objective")
                if isinstance(name, str) and not known:
                    problems.append(f"row {entry.get('row')}: it lists {name!r} as read, which is not a row")
    # against the guide
    if guide is None:
        notes.append("no guide was handed in: completeness was not checked, only the form of each row")
    else:
        same = ledger.get("guide") == guide.get("sha256")
        if not same:
            notes.append("the ledger was made from another guide than the one handed in: each row is held against the one handed in")
        for ident in wanted:
            if ident not in live:
                problems.append(f"row {ident} of the guide is not in the ledger")
        for table, entry in rows:
            ident = entry.get("row")
            if not isinstance(ident, str):
                continue
            row = wanted.get(ident)
            if row is None:
                if entry.get("unplanned") is not True:
                    problems.append(f"row {ident} is not a row of the guide: add it as unplanned = true, or take it out")
                continue
            if entry.get("unplanned") is True:
                problems.append(f"row {ident} is a row of the guide: unplanned marks only a row the guide does not hold")
            for field in ("library", "item"):
                if entry.get(field) != row[field]:
                    problems.append(f"row {ident}: {field} is {row[field]!r} in the guide: a row is never edited")
            if entry.get("item_sha256") != row["item_sha256"]:
                if same:
                    problems.append(f"row {ident}: item_sha256 is not the guide's: a row is never edited")
                else:
                    notes.append(f"row {ident}: written against another wording than the guide's")
            if table == "row" and entry.get("kind", "row") != row["kind"]:
                problems.append(f"row {ident}: kind is {row['kind']} in the guide")
    # nothing edited or dropped since an earlier version of this ledger
    if earlier is not None:
        if not isinstance(earlier, dict):
            problems.append("the earlier ledger is not a table")
        else:
            before = {(e.get("key") or e.get("row")): (t, e) for t, e in _rows(earlier) if isinstance(e.get("row"), str)}
            for key, (table, old) in sorted(before.items()):
                now = keys.get(key)
                if now is None:
                    problems.append(f"row {old.get('row')} (key {key}) of the earlier ledger is gone: a row is never dropped")
                elif now != (table, old):
                    problems.append(f"row {old.get('row')} (key {key}) was edited since the earlier ledger: "
                                    "a correction is a new row that names the old one (replaces)")
    return problems, notes


def check_files(ledger_path, guide_path=None, earlier_path=None):
    """(problems, notes, unreadable): files read as hostile input. `unreadable` lists what could not be read (exit 2)."""
    ledger, notes = records.read(Path(ledger_path))
    if ledger is None:
        return [], [], [f"the ledger cannot be read: {notes[0]}"]
    guide = early = None
    if guide_path is not None:
        data, _ = phasedoc.parse(guide_path)
        if data is None or data.get("library") != "eval":
            return [], [], ["the guide cannot be read as a phase-document/1 of EVAL"]
        if data.get("sha256") != phasedoc.data_hash(data):
            return [], [], ["the guide's data was edited by hand: its hash does not recompute"]
        guide = data
    if earlier_path is not None:
        early, enotes = records.read(Path(earlier_path))
        if early is None:
            return [], [], [f"the earlier ledger cannot be read: {enotes[0]}"]
    problems, notes = check(ledger, guide, early)
    return problems, notes, []
