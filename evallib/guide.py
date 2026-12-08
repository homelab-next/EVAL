"""`eval phase`: the scoring guide, as a `phase-document/1` (contract 17.3, revision 2).

EVAL is handed phase documents (the plan: what was to be done) and what was written down about what was done (outcomes, issues,
a Strat2Task-style document with its measures, an earlier guide and an earlier filled ledger). It lays out one row per planned
item, one per measure and one per objective, puts what was handed in BESIDE each row (`shown`), says what success would look like
only where a measure has a target, and leaves every score blank. It never scores, judges or explains.

How the rows, and what is beside them, are kept as items (the points of docs/notes.md):
  row / measure-row / objective   one per planned thing; `shown` holds For, Handed in and (a measure with a target) Success; its hash
                                  moves when the plan's wording moves or when something new is handed in for it, and says why
  before                          last time's score for a row, as carried text from an earlier filled ledger, apart from its row so
                                  that a score never moves the row's hash
  word / rule                     the legend (`legend: true`), printed after the work
"""

import re

from . import scoring
from .spine import inputs, phasedoc, records
from .spine import registry as registry_module
from .spine.canon import sha256_bytes
from .spine.text import TOKEN as PLAIN_TOKEN

TOKEN = "eval"
from . import __version__ as VERSION
LEDGER = "eval-ledger/1"
S2T_TASKING, S2T_OUTCOME = "s2t-tasking/2", "s2t-outcome/1"
TARGET = re.compile(r"(?:(at least|at most|exactly)\s+)?([0-9]{1,15})")
OPS = {"at least": "at-least", "at most": "at-most", "exactly": "equals"}
OP_WORDS = {"at-least": "at least", "at-most": "at most", "equals": "exactly"}
KIND_ORDER = ("row", "measure-row", "objective", "before", "word", "rule", "found")
NOTHING = "nothing was handed in for this row"
NO_VALUE = "no value was recorded"
SEP = " | "
HANDED = "handed in: "
LIMIT = 380


# ---------------------------------------------------------------- small helpers

def _h12(*parts):
    return sha256_bytes(":".join(parts).encode("utf-8"))[:12]


def _h8(*parts):
    return sha256_bytes(":".join(parts).encode("utf-8"))[:8]


def _plain_id(prefix, rest):
    """A plain token (at most 100 characters) from a prefix and the rest; a rest that does not fit is its hash."""
    word = f"{prefix}{rest}"
    return word if len(word) <= 100 and PLAIN_TOKEN.fullmatch(word) else f"{prefix}x{_h12(rest)}"


def row_id(library, item):
    return _plain_id(f"ROW-{library}-", item)


def measure_id(library, measure):
    return _plain_id(f"MEAS-{library}-", measure)


def objective_id(library, objective):
    return _plain_id(f"OBJ-{library}-", objective)


def measure_target(target):
    """(target, target_in_words) of a target as a Strat2Task-style document words it (contract 17.3 `measure`): a whole number,
    `{op, value}` for `at least N`, `at most N` and `exactly N`, or null with the words (a decimal, a range, a sentence)."""
    if isinstance(target, bool) or target is None or (isinstance(target, str) and not target.strip()):
        return None, None
    if isinstance(target, int):
        return (target, None) if abs(target) < 10 ** 15 else (None, str(target))
    said = " ".join(str(target).split())
    found = TARGET.fullmatch(said.casefold())
    if not found:
        return None, said
    value = int(found.group(2))
    return ({"op": OPS[found.group(1)], "value": value} if found.group(1) else value), None


def target_class(target):
    """`none`, `numeric` (a target a number can be held against) or `words` (a person reads it beside the value)."""
    value, words = measure_target(target)
    return "words" if words else "none" if value is None else "numeric"


def success_text(measure):
    """The target of a measure in plain words, or None where it has none."""
    words, target = measure.get("target_in_words"), measure.get("target")
    if isinstance(words, str) and words.strip():
        return words
    if isinstance(target, dict):
        return f"{OP_WORDS[target['op']]} {target['value']}"
    if isinstance(target, bool):
        return "true" if target else "false"
    return f"a value of {target}" if isinstance(target, int) else None


def valid_measure(measure):
    """A `measure` row of an item handed in, if it is whole (17.3), else None."""
    if not isinstance(measure, dict):
        return None
    problems = []
    phasedoc._measure_problems({"measure": measure}, "measure", problems.append)
    keys = {"id", "kind", "indicator", "target", "target_in_words"}
    return None if problems or set(measure) != keys or not isinstance(measure.get("target_in_words", ""), (str, type(None))) \
        else {k: measure[k] for k in sorted(keys)}


def _evidence_text(evidence):
    locators = [e for e in evidence if isinstance(e, str) and not phasedoc.HEX.fullmatch(e)]
    hashes = len(evidence) - len(locators)
    parts = locators + ([f"{hashes} hash" + ("es" if hashes != 1 else "")] if hashes else [])
    return "evidence " + ", ".join(parts) if parts else "no evidence named"


# ---------------------------------------------------------------- reading the Strat2Task-style document

def tasking_measures(record):
    """The measures a Strat2Task-style document holds, as contract-17 `measure` rows: [{id, kind, indicator, target,
    target_in_words}], from `measures` (a list, or a table of lists such as mop and moe: the table's key is the kind). A measure
    whose ID is not a plain token is left out. A kind that is neither mop nor moe is read as mop."""
    held = record.get("measures")
    lists = [(None, held)] if isinstance(held, list) else [(k, held[k]) for k in sorted(held) if isinstance(held[k], list)] \
        if isinstance(held, dict) else []
    found = []
    for key, rows in lists:
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("id"), str) and PLAIN_TOKEN.fullmatch(row["id"]):
                said = row.get("indicator") if isinstance(row.get("indicator"), str) and row["indicator"].strip() else row.get("question")
                raw = row.get("target") if isinstance(row.get("target"), (str, int)) else None
                kind = next((k for k in (key, row.get("kind")) if k in phasedoc.MEASURE_KINDS), "mop")
                target, words = measure_target(raw)
                found.append({"id": row["id"], "kind": kind, "target": target, "target_in_words": words,
                              "indicator": " ".join(said.split()) if isinstance(said, str) and said.strip() else row["id"]})
    return found


def tasking_objectives(record):
    found = []
    trace = record.get("trace")
    for row in trace if isinstance(trace, list) else []:
        if isinstance(row, dict) and "objective" in (row.get("level"), row.get("kind")) and isinstance(row.get("id"), str) \
                and PLAIN_TOKEN.fullmatch(row["id"]):
            said = row.get("statement") if isinstance(row.get("statement"), str) and row["statement"].strip() else row["id"]
            found.append({"id": row["id"], "text": said})
    return found


def _handed_of(item):
    """(keys, texts) of what an earlier guide's row had handed in: the keys in its `detail`, the texts in its `Handed in`."""
    detail = (item or {}).get("detail") or ""
    shown = {r.get("label"): r.get("text") for r in (item or {}).get("shown") or [] if isinstance(r, dict)}
    text = shown.get("Handed in")
    if not (detail.startswith(HANDED) and isinstance(text, str)):
        return [], []
    keys, texts = detail[len(HANDED):].split(","), text.split(SEP)
    if len(texts) == len(keys) + 1 and texts[-1].startswith("and "):
        texts = texts[:-1]
    return (keys, texts) if len(keys) == len(texts) else ([], [])


# ---------------------------------------------------------------- the build

class Build:
    def __init__(self, loaded, case, made_at):
        self.case, self.made_at = case, made_at
        self.registry = registry_module.default()
        self.loaded = loaded
        self.unused = list(self.loaded.unused())
        self.cause, self.items, self.gaps, self.assumptions, self.read = {}, {}, [], [], []
        self.old_input = self.old = None
        self.plan = {}            # (library, item id) -> (item, input, doc data)
        self.older = {}           # library -> [(input, data)] older documents of that library
        self.libs = {}            # library -> input of the newest document
        self.rows = {}            # guide row id -> what it is made from (see make_rows, make_measures)
        self.facts = {}           # guide row id -> {fact key: {"text", "cause", "rest"}}
        self.measures = {}        # a measure's own ID -> the guide row id of its measure-row
        self.assumed = set()
        self.old_items = {}

    # ---- the documents
    def documents(self):
        docs = self.loaded.documents_of(TOKEN)
        if docs:
            self.old_input, self.old = docs[0]
            self.old_items = {i["id"]: i for i in self.old.get("items", [])}
            for inp, _ in docs[1:]:
                self.unused.append({"name": inp.name, "why": "an earlier guide of this module", "fault": False, "role": "earlier"})
        mine = {id(i) for i, _ in docs}
        by_lib = {}
        for inp in self.loaded._all():
            if inp.kind == "document" and id(inp) not in mine:
                by_lib.setdefault(inp.value.get("library"), []).append((inp, inp.value))
        for lib in sorted(by_lib, key=str):
            found = sorted(by_lib[lib], key=lambda p: (p[1].get("made_at") or "", p[0].sha256), reverse=True)
            self.libs[lib] = found[0][0]
            self.older[lib] = found[1:]
            for inp, _ in found[1:]:
                self.unused.append({"name": inp.name, "why": f"an older document of {lib}: only the newest is the plan", "fault": False,
                                    "role": "earlier"})
                self.assumed.add("newest")
            for item in found[0][1].get("items", []):
                if isinstance(item, dict) and isinstance(item.get("id"), str) and PLAIN_TOKEN.fullmatch(item["id"]):
                    self.plan[(lib, item["id"])] = (item, found[0][0], found[0][1])

    def written_against(self, lib, sha):
        for _, data in self.older.get(lib, []):
            for item in data.get("items", []):
                if item.get("sha256") == sha:
                    return item.get("text")
        return None

    # ---- the rows
    def make_rows(self):
        for (lib, iid), (item, inp, data) in sorted(self.plan.items()):
            state = item.get("state")
            rid = row_id(lib, iid)
            if state == "proposed":
                self.assumed.add("proposed")
                continue
            if state == "retired" and rid not in self.old_items:
                continue
            # a row is never retired: the checker reads a retirement as the input no longer holding the item, and a plan keeps a
            # retired item in its items. The row stays to be scored and says the plan has retired the item.
            self.rows[rid] = {"kind": "row", "lib": lib, "iid": iid, "input": inp, "text": item["text"], "retired": state == "retired",
                              "rest": {"input": inp.sha256, "id": iid},
                              "cause": {"kind": "upstream-item", "input": inp.sha256, "id": iid, "name": inp.name}}
            measure = valid_measure(item.get("measure"))
            if measure:
                self.add_measure(lib, measure, {"input": inp.sha256, "id": iid},
                                 {"kind": "upstream-item", "input": inp.sha256, "id": iid, "name": inp.name})

    def add_measure(self, lib, measure, rest, cause):
        rid = measure_id(lib, measure["id"])
        if rid in self.rows or measure["id"] in self.measures:
            return
        self.rows[rid] = {"kind": "measure-row", "lib": lib, "iid": measure["id"], "text": measure["indicator"], "measure": measure,
                          "rest": rest, "cause": cause}
        self.measures[measure["id"]] = rid

    # ---- the Strat2Task-style documents
    def make_measures(self):
        taskings = sorted([(i, v) for i, v in self.loaded.records(S2T_TASKING)], key=lambda p: p[0].sha256)
        for inp, rec in taskings:
            tid = rec.get("id")
            if not (isinstance(tid, str) and PLAIN_TOKEN.fullmatch(tid)):
                self.unused.append({"name": inp.name, "why": "a tasking with no ID: its measures cannot be named", "fault": False})
                continue
            lib = self.registry.find(rec.get("library")) if isinstance(rec.get("library"), str) else None
            lib = lib["token"] if lib else "s2t"
            rest = {"input": inp.sha256, "id": tid}
            cause = {"kind": "record", "input": inp.sha256, "id": tid, "name": inp.name}
            for m in tasking_measures(rec):
                self.add_measure(lib, m, rest, cause)
            for o in tasking_objectives(rec):
                rid = objective_id(lib, o["id"])
                if rid not in self.rows:
                    self.rows[rid] = {"kind": "objective", "lib": lib, "iid": o["id"], "text": o["text"], "rest": rest, "cause": cause}

    # ---- what was handed in
    def lay(self, rid, key, text, cause, rest=None):
        self.facts.setdefault(rid, {})[key] = {"text": text, "cause": cause, "rest": rest}

    def read_outcomes(self):
        for inp, rec in sorted(self.loaded.records(records.OUTCOME), key=lambda p: p[0].sha256):
            if records.problems(rec):
                self.unused.append({"name": inp.name, "fault": True,
                                    "why": "the outcome is not whole: `eval record check` says what is wrong with it"})
                continue
            lib, iid, sha = rec["item"]["library"], rec["item"]["id"], rec["item"]["sha256"]
            held = self.plan.get((lib, iid))
            rid = row_id(lib, iid)
            if held is None or rid not in self.rows:
                self.gaps.append({"id": _plain_id("GAP-orphan-", _h12("o", inp.sha256)),
                                  "text": f"An outcome names {lib} item {iid}, which no document handed in holds.",
                                  "closes": f"hand in the {lib} document that holds {iid}, or add it to the ledger as an unplanned row",
                                  "for": "person", "carried": True})
                continue
            same = held[0].get("sha256") == sha
            said = f"outcome {rec['result']}, wording {'same' if same else 'reworded since'}"
            if not same:
                was = self.written_against(lib, sha)
                if was:
                    said += f" (written against: {was})"
            if rec.get("what"):
                said += f": {rec['what']}"
            said += f"; {_evidence_text(rec.get('evidence', []))}"
            cause = {"kind": "outcome", "input": inp.sha256, "name": inp.name}
            self.lay(rid, "a" + _h8("outcome", inp.sha256, rid), said, cause)
            for number, value in enumerate(rec.get("values", [])):
                self.lay_value(value.get("measure"), value.get("value"), value.get("unit"), inp, number, cause)

    def lay_value(self, measure, value, unit, inp, number, cause, rest=None):
        rid = self.measures.get(measure)
        if rid is None:
            self.gaps.append({"id": _plain_id("GAP-nomeasure-", _h12("m", inp.sha256, str(measure), str(number))),
                              "text": f"A value was recorded for measure {measure}, which no document handed in holds.",
                              "closes": "hand in the document that holds the measure", "for": "person", "carried": True})
            return
        self.assumed.add("value")
        self.lay(rid, "v" + _h8("value", inp.sha256, str(measure), str(number)),
                 f"recorded {value}" + (f" {unit}" if unit else ""), cause, rest)

    def read_strat_outcomes(self):
        for inp, rec in sorted(self.loaded.records(S2T_OUTCOME), key=lambda p: p[0].sha256):
            own = rec.get("id")
            plain = isinstance(own, str) and PLAIN_TOKEN.fullmatch(own)
            cause = {"kind": "record", "input": inp.sha256, "name": inp.name, **({"id": own} if plain else {})} \
                if plain or "id" not in rec else None
            rest = {"input": inp.sha256, "id": own} if plain else None
            for number, row in enumerate(rec.get("measures", []) if isinstance(rec.get("measures"), list) else []):
                if isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("value"), (str, int)):
                    self.lay_value(row["id"], row["value"], None, inp, number, cause, rest)

    def read_issues(self):
        for inp, rec in sorted(self.loaded.records(records.ISSUE), key=lambda p: p[0].sha256):
            if records.problems(rec):
                self.unused.append({"name": inp.name, "fault": True,
                                    "why": "the issue is not whole: `eval record check` says what is wrong with it"})
                continue
            said = f"issue {rec['kind']}: {rec['what']}"
            item = rec.get("item") or {}
            rid = row_id(item.get("library"), item.get("id")) if item else None
            if rid and rid in self.rows:
                self.lay(rid, "b" + _h8("issue", inp.sha256), said, {"kind": "issue", "input": inp.sha256, "name": inp.name},
                         {"input": inp.sha256, "id": inputs.lesson_id(inp.sha256)})
                continue
            if rid:
                self.gaps.append({"id": _plain_id("GAP-orphanissue-", _h12("i", inp.sha256)),
                                  "text": f"An issue names {item.get('library')} item {item.get('id')}, which no document handed in holds.",
                                  "closes": "hand in the document that holds it", "for": "person", "carried": True})
            self.gaps.append({"id": _plain_id(f"GAP-issue-{rec['phase']}-", _h8("s", inp.sha256)),
                              "text": f"Issue, no item ({rec['kind']}): {rec['what']}", "carried": True,
                              "closes": "read it", "for": "person"})

    def read_ledger(self):
        """Last time's score for each row, from the newest earlier filled ledger: one carried `before` item under its row."""
        found = []
        for inp, rec in self.loaded.records(LEDGER):
            scored = [r for r in (rec.get("row") or []) + (rec.get("objective") or []) if isinstance(r, dict)
                      and isinstance(r.get("score"), str) and r["score"].strip()]
            if not scored:
                self.unused.append({"name": inp.name, "why": "a ledger with no score in it: nothing was scored", "fault": False})
                continue
            found.append((inp, rec))
        found.sort(key=lambda p: (str(p[1].get("made_at") or ""), p[0].sha256), reverse=True)
        for inp, _ in found[1:]:
            self.unused.append({"name": inp.name, "why": "an earlier ledger: only the newest is laid beside the rows", "fault": False,
                                "role": "earlier"})
        if not found:
            return
        inp, rec = found[0]
        replaced = {r.get("replaces") for r in rec.get("row", []) if isinstance(r, dict) and r.get("replaces")}
        for table in ("row", "objective"):
            for r in rec.get(table) or []:
                if not isinstance(r, dict) or r.get("unplanned") or not isinstance(r.get("row"), str):
                    continue
                if (r.get("key") or r["row"]) in replaced or r["row"] not in self.rows or not str(r.get("score", "")).strip():
                    continue
                said = f"last time: {r['score']}"
                if r.get("reason"):
                    said += f": {r['reason']}"
                was = next((i for i in self.old_items.values() if i["id"] == r["row"] and i.get("sha256") == r.get("item_sha256")), None)
                if was and was.get("text") != self.rows[r["row"]]["text"]:
                    said += " (the plan's wording was different then)"
                ident = "B-" + _h8("before", r["row"])
                row_in_ledger = table == "row"        # an objective is not in a ledger's list `row`: a cause by the record alone
                self.items[ident] = phasedoc.new_item(
                    ident, "before", said, rests_on=[{"input": inp.sha256, "id": r["row"]}] if row_in_ledger else [],
                    group=r["row"], carried=True)
                self.cause[ident] = {"kind": "ledger-row", "input": inp.sha256, "id": r["row"], "name": inp.name} if row_in_ledger \
                    else {"kind": "record", "input": inp.sha256, "name": inp.name}

    def other_records(self):
        for schema in (records.PROPOSAL, records.DECISION):
            for inp, rec in self.loaded.records(schema):
                if schema == records.PROPOSAL:
                    self.unused.append({"name": inp.name, "why": "a proposal: EVAL makes no item from a line of text", "fault": False})
                    continue
                if records.problems(rec):
                    self.unused.append({"name": inp.name, "fault": True,
                                        "why": "the decision is not whole: `eval record check` says what is wrong with it"})
                    continue
                about = rec["about"]
                if self.registry.find(about["library"]) is not self.registry.find(TOKEN):
                    self.unused.append({"name": inp.name, "why": "a decision about another module", "fault": False})
                    continue
                mark = {"kind": "decision", "input": inp.sha256, "id": rec["id"]}
                if not records.counts(rec)[0]:
                    self.unused.append({"name": inp.name, "why": "counts for nothing: " + records.counts(rec)[1], "fault": False})
                    self.read.append({**mark, "effect": "counts-for-nothing"})
                else:
                    self.read.append({**mark, "effect": "nothing-to-change"})
        for inp in self.loaded.items:
            if inp.kind in ("text", "catalogue", "answer"):
                self.unused.append({"name": inp.name, "why": f"EVAL makes rows from phase documents only; a {inp.kind} is not used",
                                    "fault": False})

    # ---- putting it together
    def handed_in(self, rid):
        """(the segments, the keys) of what is handed in for a row: what is handed in now, and what an earlier guide held that was
        not handed in again (not handed in is not taken back). A fact keeps its key, so a new text for it is a changed row."""
        held = {k: f["text"] for k, f in self.facts.get(rid, {}).items()}
        for key, text in zip(*_handed_of(self.old_items.get(rid))):
            held.setdefault(key, text)
        return [held[k] for k in sorted(held)], sorted(held)

    def shown_of(self, rid, info):
        """The `shown` rows of a guide row: For, Handed in, and Success only where a measure has a target."""
        shown = [{"label": "For", "text": info["lib"]}]
        if info.get("retired"):
            shown.append({"label": "Plan", "text": "this item is retired in the plan; it is kept to be scored"})
        if info["kind"] == "objective":
            return shown, None
        segments, keys = self.handed_in(rid)
        nothing = NO_VALUE if info["kind"] == "measure-row" else NOTHING
        detail = None
        if segments:
            keep = len(segments)
            while keep > 1 and len(SEP.join(segments[:keep])) > LIMIT:
                keep -= 1
            text = SEP.join(segments[:keep]) + (f"{SEP}and {len(segments) - keep} more" if keep < len(segments) else "")
            detail = HANDED + ",".join(keys[:keep])
        else:
            text = nothing
        shown.append({"label": "Handed in", "text": text})
        said = success_text(info["measure"]) if info["kind"] == "measure-row" else None
        if said:
            shown.append({"label": "Success", "text": said})
        return shown, detail

    def finish(self):
        # the legend: after the work
        for kind in scoring.KINDS:
            for word, means in scoring.WORDS[kind]:
                ident = scoring.word_id(kind, word)
                self.items[ident] = phasedoc.new_item(ident, "word", means, group=f"{kind} words", legend=True)
        for ident, text in scoring.RULES:
            self.items[ident] = phasedoc.new_item(ident, "rule", text, group="rules", legend=True)
        for rid, info in sorted(self.rows.items()):
            shown, detail = self.shown_of(rid, info)
            rests = [info["rest"]]
            rests += sorted((f["rest"] for f in self.facts.get(rid, {}).values() if f["rest"]), key=lambda r: (r["input"], r["id"]))
            # what an earlier guide's row rested on that is not handed in again stays (not handed in is not taken back)
            rests += [r for r in (self.old_items.get(rid) or {}).get("rests_on", []) if r not in rests and r["id"] != info["rest"]["id"]]
            group = {"row": f"From {info['lib']}", "measure-row": f"{info['lib']} measures",
                     "objective": f"{info['lib']} objectives"}[info["kind"]]
            self.items[rid] = phasedoc.new_item(rid, info["kind"], info["text"], rests_on=rests, group=group, carried=True, shown=shown,
                                                detail=detail, measure=info.get("measure"))
            self.cause[rid] = info["cause"]
        # not handed in again is not taken back: an earlier item that nothing made this time is kept as it was
        kept_rows = 0
        for ident, old in sorted(self.old_items.items()):
            if ident not in self.items:
                self.items[ident] = old
                if old["kind"] in ("row", "measure-row", "objective") and old["state"] == "current":
                    kept_rows += 1
        if kept_rows:
            self.gaps.append({"id": "GAP-recheck", "text": f"{kept_rows} rows rest on a document or a record that was not handed in again: "
                              "they are kept as they were.", "closes": "hand the plan documents in again", "for": "hub"})
        # a retired item never returns
        for ident, item in list(self.items.items()):
            if self.old_items.get(ident, {}).get("state") == "retired":
                self.items[ident] = {**item, "state": "retired"}
        self.fill_gaps()

    def change_cause(self, rid, old, new):
        """Why a guide row changed: the plan's wording or the measure it came from, else what was newly handed in for it."""
        info = self.rows.get(rid)
        if info is None:
            return self.cause.get(rid)
        if old.get("text") != new.get("text") or old.get("measure") != new.get("measure"):
            return info["cause"]
        before = dict(zip(*_handed_of(old)))
        fresh = [f for k, f in sorted(self.facts.get(rid, {}).items()) if f["cause"] and before.get(k) != f["text"]]
        return fresh[0]["cause"] if fresh else info["cause"]

    def fill_gaps(self):
        items = self.items
        live = lambda i: i["state"] == "current"
        scoreable = [i for i in items.values() if i["kind"] in ("row", "measure-row", "objective") and live(i)]
        bare, bare_targets = [], []
        for item in sorted(items.values(), key=lambda i: i["id"]):
            if item["kind"] == "row" and live(item):
                if not any(r.get("label") == "Handed in" and r.get("text") != NOTHING for r in item.get("shown") or []):
                    bare.append(item["id"][4:])
            elif item["kind"] == "measure-row" and live(item):
                m = item.get("measure") or {}
                if m and m.get("target") is None:
                    bare_targets.append(f"{item['id'][5:]} ({'in words: read it beside the value' if m.get('target_in_words') else 'none'})")
        if bare_targets:
            self.gaps.append({"id": "GAP-targets", "text": "No target a value can be held against: " + "; ".join(bare_targets[:3])
                              + (f"; and {len(bare_targets) - 3} more" if len(bare_targets) > 3 else "") + ".",
                              "closes": "a person reads the words; a document gives the others one", "for": "person"})
        if bare:
            shown, size = [], 0
            for name in bare:
                if size + len(name) > 250:
                    break
                shown.append(name)
                size += len(name) + 2
            more = f" and {len(bare) - len(shown)} more" if len(shown) < len(bare) else ""
            self.gaps.append({"id": "GAP-none", "text": f"Nothing handed in for {len(bare)} row" + ("s" if len(bare) != 1 else "")
                              + f": {', '.join(shown)}{more}.", "closes": "hand in an outcome or issue", "for": "person"})
        if scoreable:
            self.gaps.append({"id": "GAP-score", "text": "Score the ledger: no row has a score.",
                              "closes": "`eval ledger new`, then fill it",
                              "for": "person"})
        if not self.loaded.usable():
            self.gaps.append({"id": "GAP-input", "text": "Nothing usable was handed in.", "closes":
                              "hand in the phase documents that were acted on, then the outcomes and issues written about them",
                              "for": "hub"})
        elif not any(i["kind"] == "row" for i in items.values()):
            self.gaps.append({"id": "GAP-rows", "text": "No phase document with a planned item was handed in: there is no row to score.",
                              "closes": "hand in the phase document that was acted on", "for": "hub"})
        lines = sum(len(t.lines()) for t in self.loaded.texts())
        if lines:
            self.gaps.append({"id": "GAP-lines", "text": f"{lines} lines of the owner's text were handed in: EVAL makes rows from documents only.",
                              "closes": "plan them in a phase document first", "for": "person"})
        self.gaps = sorted({g["id"]: g for g in self.gaps}.values(), key=lambda g: g["id"])

    def assume(self):
        said = {
            "newest": ("Only the newest document of a library is the plan; an older one only shows older wording.",
                       "which document is the plan"),
            "proposed": ("A planned item that is only proposed has no row: nothing was decided to be done.", "the rows"),
            "value": ("A recorded value is laid beside the measure it names; the two are never compared.", "what a value is held against"),
        }
        return [{"id": f"A-{key}", "text": said[key][0], "stands_for": said[key][1]} for key in sorted(self.assumed)]

    def headline(self):
        rows = [i for i in self.items.values() if i["kind"] == "row" and i["state"] == "current"]
        measures = [i for i in self.items.values() if i["kind"] == "measure-row" and i["state"] == "current"]
        objectives = [i for i in self.items.values() if i["kind"] == "objective" and i["state"] == "current"]
        if not rows and not measures and not objectives:
            return "Nothing to score yet: hand in the phase documents that were acted on, then the outcomes and issues; nobody has scored."
        empty = [i for i in rows if not any(r.get("label") == "Handed in" and r.get("text") != NOTHING for r in i.get("shown") or [])]
        parts = f"{len(rows)} rows" + (f", {len(measures)} measures" if measures else "") \
            + (f", {len(objectives)} objective" + ("s" if len(objectives) != 1 else "") if objectives else "")
        if rows and len(empty) == len(rows):
            return f"Nothing was handed in for any of the {len(rows)} rows: a person or an agent must score the blank ledger."
        return (f"Scoring guide, {parts}: a person or an agent scores the blank ledger; {len(empty)} rows have nothing handed in."
                if empty else f"Scoring guide, {parts}: a person or an agent scores the blank ledger; EVAL scores nothing.")


def build(paths, case=None, made_at=None):
    """The guide for some paths: the data, complete and hashed. The text is `phasedoc.render_text(data)`."""
    return build_loaded(inputs.read_all(list(paths)), case, made_at)


def build_loaded(loaded, case=None, made_at=None):
    """The guide for inputs already read (the MCP server hands in documents and records as objects)."""
    b = Build(loaded, case, made_at)
    b.documents()
    b.make_rows()
    b.make_measures()
    b.read_outcomes()
    b.read_strat_outcomes()
    b.read_issues()
    b.read_ledger()
    b.other_records()
    b.finish()
    old = b.old
    data = {
        "library": TOKEN, "version": VERSION, "case": case, "made_at": made_at, "headline": b.headline(),
        "built_from": b.loaded.built_from(),
        "revised_from": {"name": b.old_input.name, "sha256": old["sha256"]} if old else None,
        "items": [b.items[i] for i in sorted(b.items, key=lambda i: (KIND_ORDER.index(b.items[i]["kind"]), i))],
        "assumptions": b.assume(), "gaps": b.gaps, "changes": [], "proposed": [], "asked": [], "answers": [],
        "read": sorted(b.read, key=lambda r: (r["id"], r["input"])),
        "unused": [], "suggested_timing": [],
    }
    seen, unused = set(), []
    for row in b.unused:
        key = (row["name"], row["why"])
        if key not in seen:
            seen.add(key)
            unused.append(row)
    data["unused"] = sorted(unused, key=lambda r: (r["name"], r["why"]))
    new, cuts = phasedoc.prepare(data)
    if cuts:
        data["unused"] = sorted(data["unused"] + [{"name": "the guide", "why": "a text was cut at 400 characters", "fault": True}],
                                key=lambda r: (r["name"], r["why"]))
        new, _ = phasedoc.prepare(data)
    if old:
        now = {i["id"]: i for i in new["items"]}
        rows = []
        for row in phasedoc.diff(old, new):
            cause = b.change_cause(row["item"], b.old_items.get(row["item"], {}), now.get(row["item"], {})) \
                if row["change"] == "changed" else b.cause.get(row["item"])
            rows.append({**row, "cause": cause})
        data["changes"] = [r for r in rows if r["cause"]]
        new, _ = phasedoc.prepare(data)
    return new
