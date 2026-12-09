"""`eval phase`: the scoring guide, as a `phase-document/1` (contract 17.3, revision 4).

EVAL is handed phase documents (the plan: what was to be done) and what was written down about what was done (outcomes, issues,
a Strat2Task-style document with its measures, an earlier guide and an earlier filled ledger). It lays out one row per planned
item, one per measure and one per objective, puts what was handed in BESIDE each row (`beside`, which is not in the row's hash),
says what success would look like only where a measure has a target, and leaves every score blank. It never scores, judges or explains.

How the rows, and what is beside them, are kept as items (the points of docs/notes.md):
  row / measure-row / objective   one per planned thing; `for` is the module whose item it scores (in the hash), `shown` holds only
                                  Success (a measure with a target) and Plan (a retired item). Its hash moves only when the plan's
                                  wording (or the measure) moves, never when something is handed in for it
  beside (a row of the item)      what was handed in: Outcome, Evidence, Issue (carried text, the input's hash, the record's `id`) and
                                  Last time (an earlier ledger's score, cited `<row>#<key>`); a row with nothing handed in has no
                                  `beside` row for it (17.12.36): it is listed in the lane `Nothing handed in` (not in the hash)
  lane                            where a row is listed in its group: none (something handed in), `Already done by record` (the plan
                                  set it; the plan's own record is beside the row; it is no score), `Nothing handed in`
  word / rule                     the legend (`legend: true`), printed after the work
"""

import re

from . import scoring
from .spine import inputs, phasedoc, records
from .spine import registry as registry_module
from .spine.canon import sha256_bytes
from .spine.text import TOKEN as PLAIN_TOKEN, shown as shown_text

TOKEN = "eval"
from . import __version__ as VERSION
LEDGER = "eval-ledger/1"
S2T_TASKING, S2T_OUTCOME = "s2t-tasking/2", "s2t-outcome/1"
PLAIN_KIND = re.compile(r"[a-z][a-z0-9]{0,15}:[A-Za-z0-9][A-Za-z0-9._-]{0,40}")
TARGET = re.compile(r"(?:(at least|at most|exactly)\s+)?([0-9]{1,15})")
OPS = {"at least": "at-least", "at most": "at-most", "exactly": "equals"}
OP_WORDS = {"at-least": "at least", "at-most": "at most", "equals": "exactly"}
KIND_ORDER = ("row", "measure-row", "objective", "word", "rule")
HANDED = "Handed in"                  # the label an earlier revision gave its "nothing" row; read from an earlier guide, it is dropped
LANE_NONE = "Nothing handed in"
LANE_PLAN = "Already done by record"
PLAN_RECORD = "Plan's record"
LANE_NOVALUE = "No value recorded"
LANES = (None, LANE_PLAN, LANE_NONE, LANE_NOVALUE)         # the order rows are listed in a group: something handed in, done by record, nothing
L_INTENT, L_PLAN = "Intent", "Plan"          # beside a piece of work: the request is its own cell, the output is its Outcome and Evidence
LIMITS_GROUP = "Limits of the plan that bear on every row"
L_METHOD, L_TEXT = "Scored by the method", "Handed in (not on a form)"
HANDED_IN = ("Outcome", "Evidence", "Issue", L_TEXT)          # what was handed in about a piece of work (the other labels are the plan's, or a score)
RANK = {"Handed in": 0, PLAN_RECORD: 0, "Outcome": 0, "Evidence": 0, "Issue": 1, "Last time": 2, L_INTENT: 3, L_PLAN: 4,
        L_METHOD: 5, L_TEXT: 6}      # the order of the rows beside an item (an Evidence row follows its Outcome)
INTENT_KINDS = ("goal", "effect", "objective", "criteria")      # the kinds of item that say what work is for (none of them is work)
INTENT_DEPTH = 8                    # how far up through rests_on, under and group the intent is followed
NO_INTENT = "no intent was handed in for these rows, which have an outcome"

L_ALSO = "Also about this item"
SAME_ITEM = "these concern {} and may not all be wanted"       # {} is the ID of the item they concern
SAME_CLOSES = "decide which of them is wanted; deciding one does not decide the other"
NO_KIND = "measure {} does not say whether it measures performance or effectiveness"


# ---------------------------------------------------------------- small helpers

def change_of(item):
    """The `Change` word of a lesson (its `shown` row of that label), or None."""
    return next((r["text"] for r in item.get("shown") or [] if isinstance(r, dict) and r.get("label") == "Change" and isinstance(r.get("text"), str)), None)


def kind_of(label):
    """The word of a `beside` label without the record and date a part may name: `Outcome (out-1, 2027-01-04)` is an `Outcome`."""
    label = str(label)
    for word in ("Outcome", PLAN_RECORD):
        if label.startswith(word + " ("):
            return word
    return label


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


def limit_names(limit):
    """The IDs a limit names: in its text (as whole tokens), its `concerns`, its `under` and what it `rests_on`."""
    names = set(re.findall(r"[A-Za-z0-9][A-Za-z0-9._:@-]*[A-Za-z0-9]|[A-Za-z0-9]", str(limit.get("text") or "")))
    names |= {n for n in [*(limit.get("concerns") or []), *(limit.get("under") or [])] if isinstance(n, str)}
    names |= {r.get("id") for r in limit.get("rests_on") or [] if isinstance(r, dict) and isinstance(r.get("id"), str)}
    names.discard(limit.get("id"))
    return names


def fit(text):
    """One line that fits a text of a row (400 characters): a longer one keeps its beginning and says how many characters are left out; the
    whole of it stays in the input the row names."""
    line = " ".join(str(text).split())
    return line if len(line) <= 400 else f"{line[:370]} [{len(line) - 370} more characters]"


def _evidence_text(evidence):
    locators = [e for e in evidence if isinstance(e, str) and not phasedoc.HEX.fullmatch(e)]
    hashes = len(evidence) - len(locators)
    parts = locators + ([f"{hashes} hash" + ("es" if hashes != 1 else "")] if hashes else [])
    return ", ".join(parts) if parts else "none named"


# ---------------------------------------------------------------- reading the Strat2Task-style document

def tasking_measures(record):
    """The measures a Strat2Task-style document holds, as contract-17 `measure` rows: [{id, kind, indicator, target,
    target_in_words}], from `measures` (a list, or a table of lists such as mop and moe: the table's key is the kind). A measure
    whose ID is not a plain token is left out. A kind that is neither mop nor moe is `None`, never read as `mop` (17.3, C6)."""
    held = record.get("measures")
    lists = [(None, held)] if isinstance(held, list) else [(k, held[k]) for k in sorted(held) if isinstance(held[k], list)] \
        if isinstance(held, dict) else []
    found = []
    for key, rows in lists:
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("id"), str) and PLAIN_TOKEN.fullmatch(row["id"]):
                said = row.get("indicator") if isinstance(row.get("indicator"), str) and row["indicator"].strip() else row.get("question")
                raw = row.get("target") if isinstance(row.get("target"), (str, int)) else None
                kind = next((k for k in (key, row.get("kind")) if k in phasedoc.MEASURE_KINDS), None)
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


# ---------------------------------------------------------------- the build

class Build:
    def __init__(self, loaded, case, made_at, rows_from=()):
        self.case, self.made_at = case, made_at
        self.registry = registry_module.default()
        self.rows_from = {self.module_of(t) or t for t in rows_from} if rows_from else None   # None: rows from every document
        self.gave_rows = set()    # the modules a row was made from
        self.not_known = set()    # `library:kind` of the items whose kind the registry does not know: read as not work
        self.loaded = loaded
        self.unused = list(self.loaded.unused())
        self.cause, self.items, self.gaps, self.assumptions, self.read = {}, {}, [], [], []
        self.old_input = self.old = None
        self.every_row = {}       # (module, limit ID, text) -> the input: the limits that name no piece of work, said once
        self.plan = {}            # (library, item id) -> (item, input, doc data)
        self.older = {}           # library -> [(input, data)] older documents of that library
        self.libs = {}            # library -> input of the newest document
        self.rows = {}            # guide row id -> what it is made from (see make_rows, make_measures)
        self.beside = {}          # guide row id -> [(rank, input hash, order, beside row)]: what was handed in for it
        self.superseded = {}      # library -> (the superseded document's input, its data, the plan's data)
        self.ledger_read = False  # a ledger with a score was read: last time's score comes from it alone
        self.measures = {}        # a measure's own ID -> the guide row id of its measure-row
        self.assumed = set()
        self.old_items = {}
        self.lesson_rows = {}     # (the lesson's document hash, its item ID) -> the `read` row of the lesson
        self.lesson_for = {}      # (library, lesson item ID) -> {sha, note, mark, name}: a lesson addressed to this module
        self.proposed = {}        # note ID -> its row of `proposed`
        self.also = {}            # note ID -> the further causes of its change
        self.note_from = {}       # note ID -> {concerns, mark}: the `concerns` of the lesson it was made from (revision 6, the same-item rule)
        self.same_item = set()    # the notes that were named beside each other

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
            sup = found[0][1].get("supersedes")
            old = next((p for p in found[1:] if isinstance(sup, dict) and p[0].sha256 == sup.get("sha256")), None)
            if old:                      # the newest plan replaces an older one, which is handed in: outcomes may be written against it
                self.superseded[lib] = (old[0], old[1], found[0][1])

    def written_against(self, lib, sha):
        for _, data in self.older.get(lib, []):
            for item in data.get("items", []):
                if item.get("sha256") == sha:
                    return item.get("text")
        return None

    # ---- the rows
    def make_rows(self):
        """A row only for an item that is work (the registry says `acts: true` for its kind: E2) and, with `--rows-from`, of a document of
        a module named there; a measure on any item, whatever its kind, makes a measure row. A kind the registry does not know is read as
        not work and named in an assumption."""
        for (lib, iid), (item, inp, data) in sorted(self.plan.items()):
            state = item.get("state")
            rid = row_id(lib, iid)
            if state == "proposed":
                self.assumed.add("proposed")
                continue
            if state == "retired" and rid not in self.old_items:
                continue
            kind = item.get("kind")
            flag = None if item.get("legend") is True else self.registry.acts(lib, kind)
            if flag is None and item.get("legend") is not True:
                self.not_known.add(f"{self.module_of(lib) or lib}:{kind}")
            module = self.module_of(lib) or lib
            if flag is True and (self.rows_from is None or module in self.rows_from):
                self.gave_rows.add(module)
                self.make_row(rid, lib, iid, item, inp, state)
            measure = valid_measure(item.get("measure"))
            if measure:
                self.add_measure(lib, measure, {"input": inp.sha256, "id": iid},
                                 {"kind": "upstream-item", "input": inp.sha256, "id": iid, "name": inp.name}, item.get("sha256"))

    def make_row(self, rid, lib, iid, item, inp, state):
        # a row is never retired: the checker reads a retirement as the input no longer holding the item, and a plan keeps a
        # retired item in its items. The row stays to be scored and says the plan has retired the item.
        self.rows[rid] = {"kind": "row", "lib": lib, "iid": iid, "input": inp, "text": item["text"], "retired": state == "retired",
                          "rest": {"input": inp.sha256, "id": iid}, "item_sha": item.get("sha256"),
                          "cause": {"kind": "upstream-item", "input": inp.sha256, "id": iid, "name": inp.name}}
        if item.get("lane") == LANE_PLAN:         # the plan lists the item as done by a record: kept as its lane, never read as a score
            self.rows[rid]["plan_lane"] = LANE_PLAN
            said = {}                                    # the same words from two records are one part, naming both records
            for b in item.get("beside") or []:
                if isinstance(b, dict) and isinstance(b.get("text"), str):
                    names = said.setdefault(b["text"], [])
                    if isinstance(b.get("id"), str) and b["id"] not in names:
                        names.append(b["id"])
            self.rows[rid]["plan_beside"] = [{"label": PLAN_RECORD, "text": f"{', '.join(names)}: {text}" if names else text, "input": inp.sha256}
                                             for text, names in said.items()]

    def add_measure(self, lib, measure, rest, cause, item_sha=None):
        rid = self.measures.get(measure["id"]) or measure_id(lib, measure["id"])
        if rid in self.rows:         # the same measure from another document: a source of its own, a cause of a later change
            self.rows[rid]["sources"].append((cause, measure))
            return
        self.rows[rid] = {"kind": "measure-row", "lib": lib, "iid": measure["id"], "text": measure["indicator"], "measure": measure,
                          "rest": rest, "cause": cause, "sources": [(cause, measure)],
                          "item_sha": item_sha or rest["input"]}
        self.measures[measure["id"]] = rid

    # ---- lessons (revision 5, E1): a lesson for this module is read whatever its state; it proposes a note and applies nothing
    def read_lessons(self):
        held = phasedoc._lessons_for(TOKEN, list(self.loaded._all()), self.registry)
        for inp, it, lib in sorted(held, key=lambda x: (x[0].sha256, str(x[1].get("id")))):
            iid, said = it.get("id"), it.get("text")
            if not (isinstance(iid, str) and PLAIN_TOKEN.fullmatch(iid) and isinstance(said, str) and isinstance(it.get("sha256"), str)):
                continue
            mark = {"kind": "lesson", "input": inp.sha256, "id": iid}
            if phasedoc.asks_of(it) == "attention":          # 5.2 H1: read once and listed under `For your attention`; nothing is put up for a decision
                self.lesson_rows[(inp.sha256, iid)] = {**mark, "effect": "noted", "from": lib, "text": said}
                self.lesson_for[(lib, iid)] = {"sha": it["sha256"], "note": None, "mark": mark, "name": inp.name, "change": change_of(it),
                                                   "concerns": it.get("concerns")}
                if "asks" not in it:
                    self.assumed.add("asks")
                continue
            key = f"lesson {lib} {iid} {it['sha256']}"
            ident = _plain_id(f"ROW-{lib}-", f"{iid}-{it['sha256'][:8]}")
            note = next((n for n in self.old_items.values() if n.get("detail") == key), None)
            if note is None and it.get("state") != "retired":
                note = phasedoc.new_item(ident, "row", said, state="proposed", detail=key, carried=True, group="Lessons for EVAL")
                self.items[ident] = note
                self.proposed[ident] = {"id": ident, "item": None, "change": "added", "text": said, "carried": True,
                                        "cause": {**mark, "name": inp.name}}
                effect = "proposed"
            elif note is None:
                effect = "nothing-to-change"          # a retired lesson is withdrawn: nothing is proposed from it
            else:
                self.items[note["id"]] = note
                if note["state"] == "proposed":
                    self.proposed[note["id"]] = next((r for r in self.old.get("proposed", []) if r.get("id") == note["id"]), None) \
                        or {"id": note["id"], "item": None, "change": "added", "text": note["text"], "carried": True,
                            "cause": {**mark, "name": inp.name}}
                effect = {"proposed": "proposed", "current": "nothing-to-change", "retired": "rejected"}[note["state"]]
            self.lesson_rows[(inp.sha256, iid)] = {**mark, "effect": effect}
            self.lesson_for[(lib, iid)] = {"sha": it["sha256"], "note": note["id"] if note else None, "mark": mark, "name": inp.name,
                                           "change": change_of(it), "concerns": it.get("concerns")}
            if note is not None:
                self.note_from[note["id"]] = {"concerns": [c for c in it.get("concerns") or [] if isinstance(c, str)], "mark": mark}
        taken = {i.sha256 for i, _, _ in held}
        for inp in self.loaded._all():                # a LEARN document with nothing for this module says so, once
            if inp.kind == "document" and isinstance(inp.value, dict) and inp.sha256 not in taken \
                    and self.module_of(inp.value.get("library")) == phasedoc.LESSON_MODULE != TOKEN:
                self.read.append({"kind": "lesson", "input": inp.sha256, "id": inp.name, "effect": "none-for-this-module"})

    def counted(self, rec, about_item):
        """(whether the decision counts, why, the entry, the `under` of its `read` row) by the one rule of the spine; EVAL decides nothing itself."""
        counts, why, entry = records.counts(rec, about_item, self.loaded)
        under = {"entry": entry["id"], "level": rec["under"]["level"]} if counts and entry is not None else None
        return counts, why, entry, under

    @staticmethod
    def not_whole(rec):
        """`the decision is not whole: ` and the first problem `records.problems` found; where that problem quotes a clock time or a path of the
        hostile record, it is left out (the document may hold neither)."""
        said = phasedoc._short(records.problems(rec)[0])
        return "the decision is not whole: " + (said if not phasedoc._leaks([("", said)], None, ()) else "see `eval record check` for what is wrong with it")

    def known_kinds(self):
        """{ID: kind} of the items of this document so far (rows included) and of the earlier document it carries from."""
        known = {i["id"]: i["kind"] for i in self.old_items.values()}
        known.update({rid: info["kind"] for rid, info in self.rows.items()})
        known.update({i["id"]: i["kind"] for i in self.items.values()})
        return known

    def kinds_concerned(self, hit, note):
        """6.1 P1: the kinds of the EXISTING items the lesson names in `concerns` as `eval:<ID>`; failing that, the kind of the note it became."""
        known = self.known_kinds()
        named = phasedoc.lesson_concerns({"concerns": hit.get("concerns")}, TOKEN, known)
        return [known[i] for i in named] if named else ([note["kind"]] if note else [])

    def list_mark(self, rec, entry):
        """The `also` row that names the list and the entry a decision counted under."""
        listed = next((i for i, v in self.loaded.records(records.ACTIONS) if i.sha256 == rec["under"]["actions_sha256"]), None)
        return {"kind": "record", "input": rec["under"]["actions_sha256"], "id": entry["id"], **({"name": listed.name} if listed else {})}

    def lesson_decision(self, inp, rec):
        """A decision about a lesson (E1 c, d) that counts (a person's, or a delegate's under a list a person issued): accept applies nothing here (EVAL
        has no way to), reject retires the note and it is not proposed again while the lesson's hash is unchanged; one that does not count counts for
        nothing. True where it was read."""
        about = rec["about"]
        hit = self.lesson_for.get((self.module_of(about["library"]) or about["library"], about["item"]))
        if hit is None:
            return False
        mark = {"kind": "decision", "input": inp.sha256, "id": rec["id"]}
        note = self.items.get(hit["note"])
        counts, why, entry, under = self.counted(rec, {"library": TOKEN, "kinds": self.kinds_concerned(hit, note), "change": hit["change"]})
        if not counts:
            self.unused.append({"name": inp.name, "why": "counts for nothing: " + why, "fault": False})
            self.read.append({**mark, "effect": "counts-for-nothing"})
            return True
        mark = {**mark, **({"under": under} if under else {})}
        if about["item_sha256"] != hit["sha"] or note is None or (note["state"] == "retired" and rec["decision"] == "accept"):
            self.read.append({**mark, "effect": "stale"})
            return True
        effect = "nothing-to-change"
        if rec["decision"] == "reject" and note["state"] == "proposed":
            self.items[note["id"]] = {**note, "state": "retired"}
            self.proposed.pop(note["id"], None)
            self.cause[note["id"]] = {k: v for k, v in mark.items() if k != "under"} | {"name": inp.name}
            self.also[note["id"]] = [{**hit["mark"], "name": hit["name"]}, *([self.list_mark(rec, entry)] if entry is not None else [])]
            self.lesson_rows[(hit["mark"]["input"], hit["mark"]["id"])]["effect"] = "rejected"
            effect = "applied"
        elif rec["decision"] == "accept" and note["state"] == "proposed":
            self.lesson_rows[(hit["mark"]["input"], hit["mark"]["id"])]["effect"] = "nothing-to-change"
            self.items[note["id"]] = {**note, "beside": [{"label": "Decision", "text": "accepted, and this module does not know how to "
                                      "apply it: a person edits the input", "input": inp.sha256, "id": rec["id"]}]}
        self.read.append({**mark, "effect": effect})
        return True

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
                self.add_measure(lib, m, rest, cause, inp.sha256)
            for o in tasking_objectives(rec):
                rid = objective_id(lib, o["id"])
                if rid not in self.rows:
                    self.rows[rid] = {"kind": "objective", "lib": lib, "iid": o["id"], "text": o["text"], "rest": rest, "cause": cause,
                                  "item_sha": inp.sha256}

    # ---- the intent grade: for a piece of work, the four things side by side (each a `beside` row, naming the input it came from)
    def lay_intent(self):
        """Beside each piece of work: the Intent it serves where the documents handed in give it (the
        goal, and the effect or objective behind it, followed through `rests_on`, `under` and `group`), the Plan (the plan item's own
        fields, and the limits that name it; limits that name no item are legend rules, said once). The request is the row's own cell and
        the output is its Outcome and Evidence (see `read_outcomes`). Where nothing gives the intent
        there is no row: a gap says so (17.12.36). Nothing is judged; EVAL does not grade."""
        held = {i.sha256: (i, i.value) for i in self.loaded._all() if i.kind == "document" and i.sha256}
        tasks = {}
        for inp, rec in self.loaded.records(S2T_TASKING):
            task = rec.get("task")
            if isinstance(task, dict) and isinstance(task.get("id"), str) and isinstance(rec.get("id"), str):
                tasks.setdefault(task["id"], []).append((inp, rec))
        for rid, info in sorted(self.rows.items()):
            if info["kind"] != "row":
                continue
            lib, iid = info["lib"], info["iid"]
            item, inp, data = self.plan[(lib, iid)]
            for number, (inp_, rest, it) in enumerate(self.intents(item, data, inp, held)):
                module = self.module_of(rest.get("library")) or str(rest.get("library"))
                self.lay(rid, L_INTENT, fit(f"{it['kind']} {it['id']} ({module}): {it['text']}"), inp_, it["id"], number)
            for inp_, rec in sorted(tasks.get(iid, []), key=lambda p: p[0].sha256):
                for number, row in enumerate(rec.get("trace") if isinstance(rec.get("trace"), list) else []):
                    level = row.get("level") if isinstance(row, dict) else None
                    if level in INTENT_KINDS and isinstance(row.get("id"), str) and isinstance(row.get("statement"), str):
                        self.lay(rid, L_INTENT, fit(f"{level} {row['id']} (s2t, tasking {rec['id']}): {row['statement']}"), inp_, rec["id"], 100 + number)
            parts = [f"{s['label'].lower()} {s['text']}" for s in item.get("shown") or [] if isinstance(s, dict) and s.get("label") and s.get("text")]
            if item.get("concerns"):
                parts.append("concerns " + ", ".join(item["concerns"]))
            if parts:
                self.lay(rid, L_PLAN, fit(", ".join(parts)), inp, iid, 0)
            for number, limit in enumerate(self.limits(data)):
                if iid in limit_names(limit):
                    self.lay(rid, L_PLAN, fit(f"limit {limit['id']}: {limit.get('text')}"), inp, limit["id"], 1 + number)
        self.every_row = {}
        for inp, data in {i.sha256: (i, d) for (i, d) in ((p[1], p[2]) for p in self.plan.values())}.values():
            names = {iid for (lib, iid), (_, p, _) in self.plan.items() if p.sha256 == inp.sha256 and self.rows.get(row_id(lib, iid))}
            for limit in self.limits(data):
                if not (limit_names(limit) & names):
                    module = self.module_of(data.get("library")) or str(data.get("library"))
                    self.every_row[(module, limit["id"], str(limit.get("text")))] = inp

    @staticmethod
    def limits(data):
        return [i for i in data.get("items", []) if isinstance(i, dict) and i.get("kind") == "limit" and i.get("state") == "current"
                and isinstance(i.get("id"), str)]

    def intents(self, item, data, inp, held):
        """[(the input, its data, the item)] of the items that say what a piece of work is for, nearest first: a current item of a kind in
        INTENT_KINDS that the registry says is not work, reached from the plan item through `rests_on` (into a handed-in document), `under`
        and `group` (an ID of the same document)."""
        found, seen = [], {(inp.sha256, item["id"])}
        queue = [(item, data, inp)]
        for _ in range(INTENT_DEPTH):
            following = []
            for cur, cdata, cinp in queue:
                for rest in cur.get("rests_on") or []:
                    hit = held.get(rest.get("input")) if isinstance(rest, dict) else None
                    target = next((i for i in hit[1].get("items", []) if i.get("id") == rest.get("id")), None) if hit else None
                    if target is not None:
                        following.append((target, hit[1], hit[0]))
                for name in [*(cur.get("under") or []), cur.get("group")]:
                    target = next((i for i in cdata.get("items", []) if isinstance(name, str) and i.get("id") == name), None)
                    if target is not None:
                        following.append((target, cdata, cinp))
            queue = []
            for target, tdata, tinp in sorted(following, key=lambda t: (t[2].sha256, t[0].get("id", ""))):
                if (tinp.sha256, target.get("id")) in seen:
                    continue
                seen.add((tinp.sha256, target.get("id")))
                queue.append((target, tdata, tinp))
                if target.get("kind") in INTENT_KINDS and target.get("state") == "current" \
                        and self.registry.acts(tdata.get("library"), target["kind"]) is False:
                    found.append((tinp, tdata, target))
        return found

    def place_texts(self):
        """A text handed in that is no record and no phase document is carried: it is the owner's text, hashed (it is a `built_from` row). A
        line that names an ID this guide holds (a row's ID, or the ID of the planned item, measure or objective it is for) is laid beside that
        row as `Handed in (not on a form)`; the rest is counted once in a note under `unused` (never a fault)."""
        names = {}
        for rid, info in self.rows.items():
            for token in {rid, info["iid"]}:
                names.setdefault(token, set()).add(rid)
        pattern = re.compile(r"(?<![A-Za-z0-9._:@-])(" + "|".join(re.escape(t) for t in sorted(names, key=len, reverse=True))
                             + r")(?![A-Za-z0-9._:@-])") if names else None
        for inp in self.loaded.texts():
            lines = inp.lines()
            placed = 0
            for number, line in lines:
                rows = sorted({r for t in set(pattern.findall(line)) for r in names[t]}) if pattern else []
                if not rows:
                    continue
                placed += 1
                said = fit(shown_text(line, 10 ** 9)[0])
                for rid in rows:
                    self.lay(rid, L_TEXT, said, inp, inputs.line_id(line), number)
            left = len(lines) - placed
            if left or not lines:
                self.unused.append({"name": inp.name, "fault": False, "why": f"handed in and not placed: {left} of its {len(lines)} lines name "
                                    "no item this guide holds" + (f"; {placed} are laid beside their rows" if placed else "")})

    # ---- what was handed in: it goes BESIDE its row (`beside`, not in the row's hash)
    def lay(self, rid, label, text, inp, ident=None, order=0, newest=None):
        """`newest`: the place of an outcome among the outcomes of its row, newest first; it comes before the input's hash in the order."""
        row = {"label": label, "text": text, "input": inp.sha256}
        if isinstance(ident, str) and ident:
            row["id"] = ident
        key = inp.sha256 if newest is None else f"{newest:04d}"
        self.beside.setdefault(rid, []).append((RANK[kind_of(label)], key, order, row))

    def targets(self, lib, iid, sha):
        """(the guide rows a record written against a plan item belongs beside, whether the item's wording is the same as when it was
        written against, that earlier wording where it is not, the `not_carried` row of the new plan where the item was left out). A record written against an item of the plan that the
        newest plan supersedes goes beside each new item that rests on it (17.3, C8)."""
        sup = self.superseded.get(lib)
        if sup:
            old_input, old, new = sup
            was = next((i for i in old.get("items", []) if i.get("id") == iid and i.get("sha256") == sha), None)
            if was is not None:
                rows = sorted(row_id(lib, i["id"]) for i in new.get("items", []) if isinstance(i.get("id"), str)
                              and {"input": old_input.sha256, "id": iid} in i.get("rests_on", []))
                rows = [r for r in rows if r in self.rows]
                if rows:
                    same = all(self.rows[r]["text"] == was.get("text") for r in rows)
                    return rows, same, None if same else was.get("text"), None
                return [], False, None, next((r for r in new.get("not_carried", []) if r.get("item") == iid), {})
        held = self.plan.get((lib, iid))
        rid = row_id(lib, iid)
        if held is None or rid not in self.rows:
            return [], False, None, None
        same = held[0].get("sha256") == sha
        return [rid], same, None if same else self.written_against(lib, sha), None

    def read_outcomes(self):
        found = {}                   # row ID -> the outcome records written against it: (made_at, input, record, the words)
        for inp, rec in sorted(self.loaded.records(records.OUTCOME), key=lambda p: p[0].sha256):
            if records.problems(rec):
                self.unused.append({"name": inp.name, "fault": True,
                                    "why": "the outcome is not whole: `eval record check` says what is wrong with it"})
                continue
            lib, iid, sha = rec["item"]["library"], rec["item"]["id"], rec["item"]["sha256"]
            rows, same, was, left = self.targets(lib, iid, sha)
            if left is not None:
                by = f", by {left['by']}" if left.get("by") else ""
                self.gaps.append({"id": _plain_id("GAP-notcarried-", _h12("n", inp.sha256)),
                                  "text": "an outcome names an item the superseded plan held and the new plan does not carry: "
                                          f"{lib} item {iid} ({left.get('why', 'no reason was given')}{by})",
                                  "closes": "a person says whether the outcome still counts, and for which item", "for": "person",
                                  "carried": True})
                continue
            if not rows:
                self.gaps.append({"id": _plain_id("GAP-orphan-", _h12("o", inp.sha256)),
                                  "text": f"An outcome names {lib} item {iid}, which no document handed in holds.",
                                  "closes": f"hand in the {lib} document that holds {iid}, or add it to the ledger as an unplanned row",
                                  "for": "person", "carried": True})
                continue
            said = rec["result"] + ("" if same else f" (written against: {was})" if was else ", reworded since")
            if rec.get("what"):
                said += f": {rec['what']}"
            for rid in rows:
                found.setdefault(rid, []).append((str(rec.get("made_at") or ""), inp, rec, said))
                for number, value in enumerate(rec.get("values", [])):       # a score the method gave its own work: laid beside, never redone
                    self.lay(rid, L_METHOD, fit(f"by {rec['by']}: measure {value.get('measure')} is {value.get('value')}"
                                                + (f" {value['unit']}" if value.get("unit") else "")
                                                + (f" ({value['how']})" if value.get("how") else "")), inp, rec.get("id"), number)
            for number, value in enumerate(rec.get("values", [])):
                self.lay_value(value.get("measure"), value.get("value"), value.get("unit"), inp, number, rec.get("id"))
        for rid, held in sorted(found.items()):
            held.sort(key=lambda h: (h[0], h[1].sha256), reverse=True)          # newest first
            for number, (made_at, inp, rec, said) in enumerate(held):
                # two or more outcomes on one row: each names its record and the date it was made, so they can be told apart
                if len(held) > 1:
                    said = f"{rec.get('id')}, {made_at[:10]}: {said}"
                self.lay(rid, "Outcome", said, inp, rec.get("id"), 2 * number, newest=number)
                self.lay(rid, "Evidence", _evidence_text(rec.get("evidence", [])), inp, rec.get("id"), 2 * number + 1, newest=number)

    def lay_value(self, measure, value, unit, inp, number, ident):
        rid = self.measures.get(measure)
        if rid is None:
            self.gaps.append({"id": _plain_id("GAP-nomeasure-", _h12("m", inp.sha256, str(measure), str(number))),
                              "text": f"A value was recorded for measure {measure}, which no document handed in holds.",
                              "closes": "hand in the document that holds the measure", "for": "person", "carried": True})
            return
        self.assumed.add("value")
        self.lay(rid, "Outcome", f"recorded {value}" + (f" {unit}" if unit else ""), inp, ident, 2 + number)

    def read_strat_outcomes(self):
        for inp, rec in sorted(self.loaded.records(S2T_OUTCOME), key=lambda p: p[0].sha256):
            own = rec.get("id")
            plain = isinstance(own, str) and PLAIN_TOKEN.fullmatch(own)
            for number, row in enumerate(rec.get("measures", []) if isinstance(rec.get("measures"), list) else []):
                if isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("value"), (str, int)):
                    self.lay_value(row["id"], row["value"], None, inp, number, own if plain else None)

    def read_issues(self):
        for inp, rec in sorted(self.loaded.records(records.ISSUE), key=lambda p: p[0].sha256):
            if records.problems(rec):
                self.unused.append({"name": inp.name, "fault": True,
                                    "why": "the issue is not whole: `eval record check` says what is wrong with it"})
                continue
            item = rec.get("item") or {}
            rows = self.targets(item["library"], item["id"], item.get("sha256"))[0] if item else []
            if rows:
                for rid in rows:
                    self.lay(rid, "Issue", f"{rec['kind']}: {rec['what']}", inp, rec.get("id"))
                continue
            if item:
                self.gaps.append({"id": _plain_id("GAP-orphanissue-", _h12("i", inp.sha256)),
                                  "text": f"An issue names {item.get('library')} item {item.get('id')}, which no document handed in holds.",
                                  "closes": "hand in the document that holds it", "for": "person", "carried": True})
            self.gaps.append({"id": _plain_id(f"GAP-issue-{rec['phase']}-", _h8("s", inp.sha256)),
                              "text": f"Issue, no item ({rec['kind']}): {rec['what']}", "carried": True,
                              "closes": "read it", "for": "person"})

    def read_ledger(self):
        """Last time's score for each row, from the newest earlier filled ledger: a `Last time` row beside its row. A row of the
        ledger is cited `<row>#<key>` where it has a key (a correction), else `<row>`; an objective is cited the same way (C2)."""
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
        self.ledger_read = True
        inp, rec = found[0]
        replaced = {r.get("replaces") for r in rec.get("row", []) if isinstance(r, dict) and r.get("replaces")}
        for table in ("row", "objective"):
            for r in rec.get(table) or []:
                if not isinstance(r, dict) or r.get("unplanned") or not isinstance(r.get("row"), str):
                    continue
                if (r.get("key") or r["row"]) in replaced or r["row"] not in self.rows or not str(r.get("score", "")).strip():
                    continue
                said = str(r["score"]) + (f": {r['reason']}" if r.get("reason") else "")
                if isinstance(r.get("intent"), str) and r["intent"].strip():
                    said += (" " if said.rstrip()[-1:] in ".!?" else ", ") + f"intent {r['intent']}" + (f": {r['intent_why']}" if r.get("intent_why") else "")
                was = next((i for i in self.old_items.values() if i["id"] == r["row"] and i.get("sha256") == (r.get("row_sha256") or r.get("item_sha256"))), None)
                if was and was.get("text") != self.rows[r["row"]]["text"]:
                    said += " (reworded since)"
                key = r.get("key")
                self.lay(r["row"], "Last time", said, inp, f"{r['row']}#{key}" if isinstance(key, str) and key else r["row"])

    def other_records(self):
        for schema in (records.PROPOSAL, records.DECISION):
            for inp, rec in self.loaded.records(schema):
                if schema == records.PROPOSAL:
                    self.unused.append({"name": inp.name, "why": "a proposal: EVAL makes no item from a line of text", "fault": False})
                    continue
                if records.problems(rec):
                    self.unused.append({"name": inp.name, "fault": True,
                                        "why": self.not_whole(rec)})              # 6.1 P6: no read row, `counts` not asked
                    continue
                about = rec["about"]
                if self.lesson_decision(inp, rec):
                    continue
                if self.registry.find(about["library"]) is not self.registry.find(TOKEN):
                    self.unused.append({"name": inp.name, "why": "a decision about another module", "fault": False})
                    continue
                mark = {"kind": "decision", "input": inp.sha256, "id": rec["id"]}
                about_item = self.items.get(about.get("item"))
                known = self.known_kinds()
                counts, why, entry, under = self.counted(rec, {"library": TOKEN, "kinds": [known[about["item"]]] if about.get("item") in known else [],
                                                               "change": None})
                if not counts:
                    self.unused.append({"name": inp.name, "why": "counts for nothing: " + why, "fault": False})
                    self.read.append({**mark, "effect": "counts-for-nothing"})
                else:
                    self.read.append({**mark, **({"under": under} if under else {}), "effect": "nothing-to-change"})
        for inp in self.loaded.items:
            if inp.kind in ("catalogue", "answer"):
                self.unused.append({"name": inp.name, "why": f"EVAL makes rows from phase documents only; a {inp.kind} is not used",
                                    "fault": False})

    # ---- putting it together
    def beside_of(self, rid, info):
        """The `beside` rows of a guide row, in a fixed order: what was handed in now; what an earlier guide held beside the row
        whose record is not handed in again (not handed in is not taken back); the plan's own record beside an item it lists as already
        done. Where nothing was handed in there is no row (17.12.36): the lane says it. None of it is in the row's hash."""
        held = self.loaded.hashes()
        rows = list(self.beside.get(rid, []))
        for number, old in enumerate((self.old_items.get(rid) or {}).get("beside") or []):
            if old.get("label") == HANDED or old.get("input") in held or (old.get("label") == "Last time" and self.ledger_read):
                continue
            rows.append((RANK.get(kind_of(old.get("label")), 3), old.get("input", ""), 100 + number, dict(old)))
        for number, row in enumerate(info.get("plan_beside") or []):
            rows.append((RANK[PLAN_RECORD], info["rest"]["input"], 50 + number, row))
        said, out = set(), []
        for _, _, _, row in sorted(rows, key=lambda t: (t[0], t[1], t[2])):
            if (row.get("label"), row.get("text")) not in said:        # the same label and words are said once on a row
                said.add((row.get("label"), row.get("text")))
                out.append(row)
        return out

    def shown_of(self, info):
        """The `shown` rows of a guide row: Success only where a measure has a target, and Plan for a retired item (never more than four
        columns). The module it is for is `for`; what was handed in is `beside`."""
        shown = []
        if info.get("retired"):
            shown.append({"label": "Plan", "text": "this item is retired in the plan; it is kept to be scored"})
        said = success_text(info["measure"]) if info["kind"] == "measure-row" else None
        if said:
            shown.append({"label": "Success", "text": said})
        return shown

    def lane_of(self, info, beside):
        """Where a row is listed in its group (17.3, D6), never what it says: the plan's lane `Already done by record` is kept as the
        plan set it (it is no score); else a planned item with nothing handed in is under `Nothing handed in` and a measure row with no
        recorded value under `No value recorded`. An objective has none."""
        if info.get("plan_lane") == LANE_PLAN:
            return LANE_PLAN
        if info["kind"] == "row" and not any(kind_of(r["label"]) in HANDED_IN for r in beside):
            return LANE_NONE
        if info["kind"] == "measure-row" and not any(kind_of(r["label"]) == "Outcome" for r in beside):
            return LANE_NOVALUE
        return None

    def module_of(self, lib):
        found = self.registry.find(lib) if isinstance(lib, str) else None
        return found["token"] if found else None

    def finish(self):
        # the legend: after the work
        for kind in scoring.KINDS:
            for word, means in scoring.WORDS[kind]:
                ident = scoring.word_id(kind, word)
                self.items[ident] = phasedoc.new_item(ident, "word", means, group=f"{kind} words", legend=True)
        for ident, text in scoring.RULES:
            self.items[ident] = phasedoc.new_item(ident, "rule", text, group="rules", legend=True)
        for number, key in enumerate(sorted(self.every_row), len(scoring.RULES) + 1):       # limits that name no item: said once, never per row
            ident = f"RULE-{min(number, 99):02d}"
            module, lid, text = key
            said = f"limit {lid} of the {module} plan: {text}"
            if ident in self.items:      # more than the 99 the registry's shape allows: the rest are said in the last block
                said = self.items[ident]["text"] + f"; {said}"
            self.items[ident] = phasedoc.new_item(ident, "rule", said, group=LIMITS_GROUP, legend=True)
        for rid, info in sorted(self.rows.items()):
            group = {"row": f"From {info['lib']}", "measure-row": f"{info['lib']} measures",
                     "objective": f"{info['lib']} objectives"}[info["kind"]]
            beside = self.beside_of(rid, info)
            self.items[rid] = phasedoc.new_item(rid, info["kind"], info["text"], rests_on=[info["rest"]], group=group, carried=True,
                                                shown=self.shown_of(info), beside=beside, measure=info.get("measure"),
                                                lane=self.lane_of(info, beside), for_=self.module_of(info["lib"]),
                                                detail=info.get("item_sha"))
            self.cause[rid] = info["cause"]
        # not handed in again is not taken back: an earlier item that nothing made this time is kept as it was
        kept_rows = 0
        for ident, old in sorted(self.old_items.items()):
            if ident not in self.items and old.get("group") != LIMITS_GROUP:
                self.items[ident] = old if old["kind"] in KIND_ORDER else {**old, "state": "retired"}   # an item no longer made is retired
                if old["kind"] in ("row", "measure-row", "objective") and old["state"] == "current":
                    kept_rows += 1
        if kept_rows:
            self.gaps.append({"id": "GAP-recheck", "text": f"{kept_rows} rows rest on a document or a record that was not handed in again: "
                              "they are kept as they were.", "closes": "hand the plan documents in again", "for": "hub"})
        # a retired item never returns
        for ident, item in list(self.items.items()):
            if self.old_items.get(ident, {}).get("state") == "retired":
                self.items[ident] = {**item, "state": "retired"}
        self.name_same_item()
        self.fill_gaps()

    def name_same_item(self):
        """Revision 6 (6.1 P3, P4): where two or more notes made from lessons (waiting, or applied in THIS document: a note applied in an earlier document is an item like any other)
        concern the same item of this document, each carries a `beside` row `Also about this item` naming the others (`id`: the other note's ID in this
        document, `text`: its text, no `input`), made afresh for each document and never carried. The document holds ONE gap for a person while at least
        one of them still waits; its `items` are the note IDs. The item a note concerns is the item its lesson names in `concerns` as `eval:<ID>`.
        EVAL chooses nothing between them, and deciding one decides nothing about the other."""
        for ident, note in list(self.items.items()):             # never carried from the earlier document
            if any(b.get("label") == L_ALSO for b in note.get("beside") or []):
                self.items[ident] = {**note, "beside": [b for b in note["beside"] if b.get("label") != L_ALSO]}
        about = {}
        for ident, found in sorted(self.note_from.items()):
            note = self.items.get(ident)
            if note is None or not (ident in self.proposed or ident in self.also):       # waiting, or applied in THIS document (6.1 P4, narrowed)
                continue
            for entry in found["concerns"]:
                token, _, target = entry.partition(":")
                if self.module_of(token) == TOKEN and target in self.items and target != ident:
                    about.setdefault(target, []).append(ident)
                    break
        groups = []
        for target, notes in sorted(about.items()):
            if len(notes) < 2:
                continue
            for ident in notes:
                mine = list(self.items[ident].get("beside") or [])
                mine += [{"label": L_ALSO, "id": other, "text": self.items[other]["text"]} for other in notes if other != ident]
                self.items[ident] = {**self.items[ident], "beside": mine}
            if any(self.items[n]["state"] == "proposed" for n in notes):
                groups.append((target, sorted(notes)))
        for target, notes in groups:         # one gap for each item the rows concern, the item named in its words
            self.gaps.append({"id": "GAP-sameitem" if len(groups) == 1 else _plain_id("GAP-sameitem-", target),
                              "text": SAME_ITEM.format(target), "closes": SAME_CLOSES, "for": "person", "items": notes})

    def change_causes(self, rid, old, new):
        """Why a guide row changed, as a list (the first is the `cause`, the rest are `also`): the plan's wording, or each document
        whose measure moved. What was handed in is beside the row and never changes it."""
        info = self.rows.get(rid)
        if info is None:
            return [self.cause.get(rid)]
        found = []
        if old.get("text") != new.get("text"):
            found.append(info["cause"])
        if old.get("measure") != new.get("measure"):
            found += [c for c, m in info["sources"] if m != old.get("measure")]
        found = found or [info["cause"]]
        return [c for n, c in enumerate(found) if c not in found[:n]]

    def fill_gaps(self):
        items = self.items
        live = lambda i: i["state"] == "current"
        scoreable = [i for i in items.values() if i["kind"] in ("row", "measure-row", "objective") and live(i)]
        bare, bare_targets, no_value, no_kind, no_intent = [], [], [], [], []
        for item in sorted(items.values(), key=lambda i: i["id"]):
            if item["kind"] == "row" and live(item):
                if not any(kind_of(r.get("label")) == "Outcome" for r in item.get("beside") or []):
                    bare.append(item["id"])                    # a row with no outcome is named here, once
                elif not any(r.get("label") == L_INTENT for r in item.get("beside") or []):
                    no_intent.append(item["id"])               # a row that has an outcome and no intent text is named here only
            elif item["kind"] == "measure-row" and live(item):
                m = item.get("measure") or {}
                if not any(kind_of(r.get("label")) == "Outcome" for r in item.get("beside") or []):
                    no_value.append(item["id"])
                if m and m.get("kind") is None:
                    no_kind.append(item["id"])
                if m and m.get("target") is None:
                    bare_targets.append(item["id"])
        # many items, one gap (E5): the IDs are its `items`, and each row still sits under its lane
        for ident, found, text, closes in (
                ("GAP-kind", no_kind, "a measure does not say whether it measures performance or effectiveness",
                 "a document says whether each measure is of performance or of effectiveness"),
                ("GAP-targets", bare_targets, "no target a value can be held against: a person reads the words beside the value where "
                 "the target is in words, and a document gives the others one", "a person reads the words; a document gives the others one"),
                ("GAP-novalue", no_value, "no value was recorded for these measures", "hand in an outcome or a Strat2Task-style outcome that records a value"),
                ("GAP-none", bare, "no outcome was handed in for these rows", "hand in an outcome"),
                ("GAP-nointent", no_intent, NO_INTENT,
                 "hand in the goal, effect or objective document its plan item rests on, or a Strat2Task-style document that names the task's objective")):
            if found:
                self.gaps.append({"id": ident, "text": text, "closes": closes, "for": "person", "items": found})
        if self.rows_from:
            mute = sorted(t for t in self.rows_from if t not in self.gave_rows)
            if mute:
                self.gaps.append({"id": "GAP-rowsfrom", "text": "--rows-from names modules that gave no row: " + ", ".join(mute) + ".",
                                  "closes": "hand in a document of that module with an item that is work, or take the name out", "for": "person"})
        if scoreable:
            self.gaps.append({"id": "GAP-score", "text": "Score the ledger: no row has a score.",
                              "closes": "`eval ledger new`, then fill it",
                              "for": "person"})
        if not self.loaded.usable():
            self.gaps.append({"id": "GAP-input", "text": "Nothing usable was handed in.", "closes":
                              "hand in the phase documents that were acted on, then the outcomes and issues written about them",
                              "for": "hub"})
        elif not any(i["kind"] == "row" for i in items.values()):
            self.gaps.append({"id": "GAP-rows", "text": "No planned item that is work was handed in: there is no row to score.",
                              "closes": "hand in the phase document that was acted on", "for": "hub"})
        self.gaps = sorted({g["id"]: g for g in self.gaps}.values(), key=lambda g: g["id"])

    def assume(self):
        said = {
            "newest": ("Only the newest document of a library is the plan.",
                       "which document is the plan"),
            "proposed": ("A planned item that is only proposed has no row: nothing was decided to be done.", "the rows"),
            "value": ("A recorded value is laid beside its measure, never compared.", "what a value is held against"),
            "asks": ("An item addressed to EVAL that does not say what it asks is read as asking for attention.", phasedoc.NO_ASKS),
        }
        found = [{"id": f"A-{key}", "text": said[key][0], "stands_for": said[key][1]} for key in sorted(self.assumed)]
        if self.not_known:
            named = sorted(k for k in self.not_known if PLAIN_KIND.fullmatch(k))
            shown, size = [], 0
            for name in named:
                if size + len(name) > 250:
                    break
                shown.append(name)
                size += len(name) + 2
            left = len(self.not_known) - len(shown)
            found.append({"id": "A-kinds", "text": "An item of a kind the registry does not know is read as not work and has no row; "
                          "left out: " + ", ".join(shown) + (f" and {left} more" if left else "") + ".",
                          "stands_for": "which items are work"})
        if self.rows_from is None and len(self.gave_rows) > 1:       # 5.2 H6: items that are work from more than one module
            found.append({"id": "A-rows", "text": "Rows come from every document handed in; these modules gave rows: "
                          + ", ".join(sorted(self.gave_rows)) + ". Work may be counted twice: two documents may plan one piece of work; say --rows-from.",
                          "stands_for": "which documents say what is work"})
        return sorted(found, key=lambda a: a["id"])

    def headline(self):
        rows = [i for i in self.items.values() if i["kind"] == "row" and i["state"] == "current"]
        measures = [i for i in self.items.values() if i["kind"] == "measure-row" and i["state"] == "current"]
        objectives = [i for i in self.items.values() if i["kind"] == "objective" and i["state"] == "current"]
        if not rows and not measures and not objectives:
            return "Nothing to score yet: hand in the phase documents that were acted on, then the outcomes and issues; nobody has scored."
        empty = [i for i in rows if not any(kind_of(r.get("label")) in ("Outcome", "Issue", L_TEXT) for r in i.get("beside") or [])]
        parts = f"{len(rows)} rows" + (f", {len(measures)} measures" if measures else "") \
            + (f", {len(objectives)} objective" + ("s" if len(objectives) != 1 else "") if objectives else "")
        if rows and len(empty) == len(rows):
            return f"Nothing was handed in for any of the {len(rows)} rows: a person or an agent must score the blank ledger."
        return (f"Scoring guide, {parts}: EVAL scores nothing; {len(empty)} rows have nothing handed in."
                if empty else f"Scoring guide, {parts}: a person or an agent scores the blank ledger; EVAL scores nothing.")


def build(paths, case=None, made_at=None, rows_from=()):
    """The guide for some paths: the data, complete and hashed. The text is `phasedoc.render_text(data)`. `rows_from`: the tokens of the
    modules whose documents may give rows (E2); none: every document may."""
    return build_loaded(inputs.read_all(list(paths)), case, made_at, rows_from)


def build_loaded(loaded, case=None, made_at=None, rows_from=()):
    """The guide for inputs already read (the MCP server hands in documents and records as objects)."""
    b = Build(loaded, case, made_at, rows_from)
    b.documents()
    b.make_rows()
    b.make_measures()
    b.lay_intent()
    b.read_outcomes()
    b.read_strat_outcomes()
    b.read_issues()
    b.read_ledger()
    b.read_lessons()
    b.other_records()
    b.place_texts()
    b.finish()
    old = b.old
    data = {
        "library": TOKEN, "version": VERSION, "case": case, "made_at": made_at, "headline": b.headline(),
        "built_from": b.loaded.built_from(),
        "revised_from": {"name": b.old_input.name, "sha256": old["sha256"]} if old else None,
        "items": [b.items[i] for i in sorted(b.items, key=lambda i: (KIND_ORDER.index(b.items[i]["kind"]), LANES.index(b.items[i].get("lane")), i))],
        "assumptions": b.assume(), "gaps": b.gaps, "changes": [], "proposed": [b.proposed[i] for i in sorted(b.proposed)], "asked": [], "answers": [],
        "read": sorted([*b.read, *b.lesson_rows.values()], key=lambda r: (r["id"], r["input"])),
        "unused": [], "suggested_timing": [],
    }
    if b.rows_from:
        data["arguments"] = {"rows_from": sorted(b.rows_from)}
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
            causes = b.change_causes(row["item"], b.old_items.get(row["item"], {}), now.get(row["item"], {})) \
                if row["change"] == "changed" else [b.cause.get(row["item"])]
            causes = [*causes, *b.also.get(row["item"], [])] if causes[0] else causes
            rows.append({**row, "cause": causes[0], **({"also": causes[1:]} if len(causes) > 1 else {})})
        data["changes"] = [r for r in rows if r["cause"]]
        new, _ = phasedoc.prepare(data)
    return new
