"""`eval phase`: the scoring guide, as a `phase-document/1` (contract 17.3).

EVAL is handed phase documents (the plan: what was to be done) and what was written down about what was done (outcomes, issues,
a Strat2Task-style document with its measures, an earlier guide and an earlier filled ledger). It lays out one row per planned
item, one per measure and one per objective, puts what was handed in BESIDE each row, says what success would look like and how to
score, and leaves every score blank. It never scores, judges or explains.

How the rows, and what is beside them, are kept as items (the points of docs/notes.md):
  row / measure-row / objective   one per planned thing; its hash moves only when the plan's own wording moves
  found                           one line of what was handed in for a row (an outcome, an issue, a value, or `nothing was handed in`)
  before                          last time's score for a row, as carried text from an earlier filled ledger
  word / rule                     the legend, printed once
"""

import re

from . import scoring
from .spine import inputs, phasedoc, records
from .spine import registry as registry_module
from .spine.canon import sha256, sha256_bytes
from .spine.text import TOKEN as PLAIN_TOKEN

TOKEN = "eval"
VERSION = "0.1.0"
LEDGER = "eval-ledger/1"
S2T_TASKING, S2T_OUTCOME = "s2t-tasking/2", "s2t-outcome/1"
SUCCESS = "as worded"
TARGET = re.compile(r"(?:(?:at least|at most|exactly|more than|less than)\s+)?[0-9]+")
KIND_ORDER = ("row", "measure-row", "objective", "found", "before", "word", "rule")


# ---------------------------------------------------------------- small helpers

def _safe(why):
    """A reason that quotes a record, with any path or clock time in it taken out: what a record says is never carried into a
    place that is not marked as carried text."""
    return phasedoc._CLOCK.sub("[time]", phasedoc._PATH.sub("[path]", why))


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


def target_class(target):
    """(`none`, `numeric` or `words`): a target of a few plain words and a number is laid beside a value as it is; anything else is
    in words, which a person reads (EVAL never compares the two)."""
    if target in (None, "") or (isinstance(target, str) and not target.strip()):
        return "none"
    word = " ".join(str(target).casefold().split())
    return "numeric" if TARGET.fullmatch(word) else "words"


def _evidence_text(evidence):
    locators = [e for e in evidence if isinstance(e, str) and not phasedoc.HEX.fullmatch(e)]
    hashes = len(evidence) - len(locators)
    parts = locators + ([f"{hashes} hash" + ("es" if hashes != 1 else "")] if hashes else [])
    return "evidence " + ", ".join(parts) if parts else "no evidence named"


# ---------------------------------------------------------------- reading the Strat2Task-style document

def tasking_measures(record):
    """The measures a Strat2Task-style document holds: [{id, indicator, target}], from `measures` (a list, or a table of lists
    such as mop and moe). A measure with an ID that is not a plain token is left out."""
    held = record.get("measures")
    lists = [held] if isinstance(held, list) else [held[k] for k in sorted(held) if isinstance(held[k], list)] \
        if isinstance(held, dict) else []
    found = []
    for rows in lists:
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("id"), str) and PLAIN_TOKEN.fullmatch(row["id"]):
                said = row.get("indicator") if isinstance(row.get("indicator"), str) and row["indicator"].strip() else row.get("question")
                found.append({"id": row["id"], "indicator": said if isinstance(said, str) and said.strip() else row["id"],
                              "target": row.get("target") if isinstance(row.get("target"), (str, int)) and not isinstance(row.get("target"), bool) else None})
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


def task_ids(record):
    """The item IDs a tasking is about, so that its measures' targets can be named on the row of that item."""
    ids = set()
    task = record.get("task")
    for value in (record.get("id"), task.get("id") if isinstance(task, dict) else None):
        if isinstance(value, str):
            ids.add(value)
            if value.startswith("TK-"):
                ids.add(value[3:])
    return ids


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
        self.rows = {}            # guide row id -> {"kind", "lib", "item", "input", "iid", "sha"}
        self.facts = {}           # guide row id -> {fact id: (text, rests_on, cause)}
        self.assumed = set()

    # ---- the documents
    def documents(self):
        docs = self.loaded.documents_of(TOKEN)
        if docs:
            self.old_input, self.old = docs[0]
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
        retired_old = {i["id"]: i for i in (self.old or {}).get("items", [])}
        for (lib, iid), (item, inp, data) in sorted(self.plan.items()):
            state = item.get("state")
            rid = row_id(lib, iid)
            if state == "proposed":
                self.assumed.add("proposed")
                continue
            if state == "retired" and rid not in retired_old:
                continue
            self.rows[rid] = {"kind": "row", "lib": lib, "iid": iid, "input": inp, "sha": item.get("sha256")}
            # a row is never retired: the checker reads a retirement as the input no longer holding the item, and a plan keeps a
            # retired item in its items. The row stays to be scored and says the plan has retired the item.
            row = phasedoc.new_item(rid, "row", item["text"], rests_on=[{"input": inp.sha256, "id": iid}],
                                    detail=SUCCESS + ("; the plan has retired this item" if state == "retired" else ""),
                                    group=f"From {lib}", carried=True)
            self.items[rid] = row
            self.cause[rid] = {"kind": "upstream-item", "input": inp.sha256, "id": iid, "name": inp.name}

    # ---- the Strat2Task-style documents
    def anchor(self, record, inp, tid):
        """The cause of a row made from a Strat2Task-style record. Contract 17.5 knows only upstream ITEMS of phase documents as
        a cause of this kind, so the row is anchored to the planned item the tasking is about, where a handed-in plan holds it."""
        for ident in sorted(task_ids(record)):
            for (lib, iid), (_, plan_input, _) in sorted(self.plan.items()):
                if iid == ident:
                    return {"kind": "upstream-item", "input": plan_input.sha256, "id": iid, "name": plan_input.name}
        return {"kind": "upstream-item", "input": inp.sha256, "id": tid, "name": inp.name}

    def make_measures(self):
        self.measures = {}   # measure id -> {"row", "target", "class"}
        taskings = sorted([(i, v) for i, v in self.loaded.records(S2T_TASKING)], key=lambda p: p[0].sha256)
        for inp, rec in taskings:
            tid = rec.get("id")
            if not (isinstance(tid, str) and PLAIN_TOKEN.fullmatch(tid)):
                self.unused.append({"name": inp.name, "why": "a tasking with no ID: its measures cannot be named", "fault": False})
                continue
            lib = self.registry.find(rec.get("library")) if isinstance(rec.get("library"), str) else None
            lib = lib["token"] if lib else "s2t"
            for m in tasking_measures(rec):
                rid = measure_id(lib, m["id"])
                if rid in self.items:
                    continue
                klass = target_class(m["target"])
                says = {"none": "no target", "numeric": f"target {' '.join(str(m['target']).split())}", "words": "target in words"}[klass]
                text = m["indicator"] + (f" (target: {m['target']})" if klass != "none" else "")
                self.items[rid] = phasedoc.new_item(rid, "measure-row", text, rests_on=[{"input": inp.sha256, "id": tid}], detail=says,
                                                    group=f"{lib} measures", carried=True)
                self.rows[rid] = {"kind": "measure-row", "lib": lib, "iid": m["id"], "input": inp, "tid": tid, "sha": None,
                                  "anchor": self.anchor(rec, inp, tid)}
                self.cause[rid] = self.rows[rid]["anchor"]
                self.measures[m["id"]] = {"row": rid, "target": m["target"], "class": klass}
                for ident in task_ids(rec):
                    link = row_id(next((k[0] for k in self.plan if k[1] == ident), ""), ident)
                    if link in self.items and f"measure {m['id']}:" not in (self.items[link].get("detail") or "") and klass != "none":
                        self.items[link]["detail"] += f"; measure {m['id']}: {says}"
            for o in tasking_objectives(rec):
                rid = objective_id(lib, o["id"])
                if rid not in self.items:
                    self.items[rid] = phasedoc.new_item(rid, "objective", o["text"], rests_on=[{"input": inp.sha256, "id": tid}],
                                                        detail="scored by a person who has read its rows", group=f"{lib} objectives",
                                                        carried=True)
                    self.rows[rid] = {"kind": "objective", "lib": lib, "iid": o["id"], "input": inp, "tid": tid, "sha": None,
                                      "anchor": self.anchor(rec, inp, tid)}
                    self.cause[rid] = self.rows[rid]["anchor"]

    # ---- what was handed in
    def lay(self, rid, fid, text, rests_on, cause):
        self.facts.setdefault(rid, {})[fid] = (text, rests_on, cause)

    def value_text(self, measure_id_, value, unit):
        said = f"recorded {value}" + (f" {unit}" if unit else "")
        info = self.measures[measure_id_]
        return said + ("; no target" if info["class"] == "none" else
                       f"; target {' '.join(str(info['target']).split())}" if info["class"] == "numeric" else
                       f"; target in words: {' '.join(str(info['target']).split())}")

    def read_outcomes(self):
        for inp, rec in sorted(self.loaded.records(records.OUTCOME), key=lambda p: p[0].sha256):
            found = records.problems(rec)
            if found:
                self.unused.append({"name": inp.name, "why": "the outcome is not whole: " + _safe(found[0]), "fault": True})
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
            ref = [{"input": held[1].sha256, "id": iid}]
            cause = {"kind": "upstream-item", "input": held[1].sha256, "id": iid, "name": held[1].name}
            self.lay(rid, "F-" + _h8("outcome", inp.sha256, rid), said, ref, cause)
            for number, value in enumerate(rec.get("values", [])):
                self.lay_value(value.get("measure"), value.get("value"), value.get("unit"), inp, number, cause)

    def lay_value(self, measure, value, unit, inp, number, cause=None):
        info = self.measures.get(measure)
        if info is None:
            self.gaps.append({"id": _plain_id("GAP-nomeasure-", _h12("m", inp.sha256, str(measure), str(number))),
                              "text": f"A value was recorded for measure {measure}, which no document handed in holds.",
                              "closes": "hand in the document that holds the measure", "for": "person", "carried": True})
            return
        row = self.rows[info["row"]]
        ref = [{"input": row["input"].sha256, "id": row["tid"]}]
        cause = cause or row["anchor"]
        self.lay(info["row"], "F-" + _h8("value", inp.sha256, str(measure), str(number)),
                 self.value_text(measure, value, unit), ref, cause)

    def read_strat_outcomes(self):
        for inp, rec in sorted(self.loaded.records(S2T_OUTCOME), key=lambda p: p[0].sha256):
            for number, row in enumerate(rec.get("measures", []) if isinstance(rec.get("measures"), list) else []):
                if isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("value"), (str, int)):
                    self.lay_value(row["id"], row["value"], None, inp, number)

    def read_issues(self):
        for inp, rec in sorted(self.loaded.records(records.ISSUE), key=lambda p: p[0].sha256):
            found = records.problems(rec)
            if found:
                self.unused.append({"name": inp.name, "why": "the issue is not whole: " + _safe(found[0]), "fault": True})
                continue
            lesson = inputs.lesson_id(inp.sha256)
            said = f"issue {rec['kind']}: {rec['what']}"
            ref = [{"input": inp.sha256, "id": lesson}]
            cause = {"kind": "lesson", "input": inp.sha256, "id": lesson, "name": inp.name}
            item = rec.get("item") or {}
            rid = row_id(item.get("library"), item.get("id")) if item else None
            if rid and rid in self.rows:
                self.lay(rid, "F-" + _h8("issue", inp.sha256), said, ref, cause)
                continue
            if rid:
                self.gaps.append({"id": _plain_id("GAP-orphanissue-", _h12("i", inp.sha256)),
                                  "text": f"An issue names {item.get('library')} item {item.get('id')}, which no document handed in holds.",
                                  "closes": "hand in the document that holds it", "for": "person", "carried": True})
            self.gaps.append({"id": _plain_id(f"GAP-issue-{rec['phase']}-", _h8("s", inp.sha256)),
                              "text": f"Issue, no item ({rec['kind']}): {rec['what']}", "carried": True,
                              "closes": "read it", "for": "person"})

    def read_ledger(self):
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
        for r in [*rec.get("row", []), *rec.get("objective", [])]:
            if not isinstance(r, dict) or r.get("unplanned") or not isinstance(r.get("row"), str):
                continue
            if (r.get("key") or r["row"]) in replaced or r["row"] not in self.rows or not str(r.get("score", "")).strip():
                continue
            info = self.rows[r["row"]]
            said = f"last time: {r['score']}"
            if r.get("reason"):
                said += f": {r['reason']}"
            now = phasedoc.item_sha256(self.items[r["row"]])
            if r.get("item_sha256") not in (None, now):
                said += " (the row was worded differently then)"
            ref_id = info.get("iid") if info["kind"] == "row" else info["tid"]
            ref = [{"input": info["input"].sha256, "id": ref_id}]
            cause = self.cause[r["row"]]
            self.items["B-" + _h8("before", r["row"])] = phasedoc.new_item(
                "B-" + _h8("before", r["row"]), "before", said, rests_on=ref, group=r["row"], carried=True)
            self.cause["B-" + _h8("before", r["row"])] = cause

    def other_records(self):
        for schema in (records.PROPOSAL, records.DECISION):
            for inp, rec in self.loaded.records(schema):
                if schema == records.PROPOSAL:
                    self.unused.append({"name": inp.name, "why": "a proposal: EVAL makes no item from a line of text", "fault": False})
                    continue
                found = records.problems(rec)
                if found:
                    self.unused.append({"name": inp.name, "why": "the decision is not whole: " + _safe(found[0]), "fault": True})
                    continue
                about = rec["about"]
                if self.registry.find(about["library"]) is not self.registry.find(TOKEN):
                    self.unused.append({"name": inp.name, "why": "a decision about another module", "fault": False})
                    continue
                mark = {"kind": "decision", "input": inp.sha256, "id": rec["id"]}
                if not records.counts(rec)[0]:
                    self.unused.append({"name": inp.name, "why": "counts for nothing: " + _safe(records.counts(rec)[1]), "fault": False})
                    self.read.append({**mark, "effect": "counts-for-nothing"})
                else:
                    self.read.append({**mark, "effect": "nothing-to-change"})
        for inp in self.loaded.items:
            if inp.kind in ("text", "catalogue", "answer"):
                self.unused.append({"name": inp.name, "why": f"EVAL makes rows from phase documents only; a {inp.kind} is not used",
                                    "fault": False})

    # ---- putting it together
    def finish(self):
        old_items = {i["id"]: i for i in (self.old or {}).get("items", [])}
        # the legend
        for kind in scoring.KINDS:
            for word, means in scoring.WORDS[kind]:
                ident = scoring.word_id(kind, word)
                self.items[ident] = phasedoc.new_item(ident, "word", means, group=f"{kind} words")
        for ident, text in scoring.RULES:
            self.items[ident] = phasedoc.new_item(ident, "rule", text, group="rules")
        # what was handed in, beside each row (a row with nothing handed in has no line: the text says so)
        for rid, info in sorted(self.rows.items()):
            for fid, (text, ref, cause) in sorted(self.facts.get(rid, {}).items()):
                self.items[fid] = phasedoc.new_item(fid, "found", text, rests_on=ref, group=rid, carried=True)
                self.cause[fid] = cause
        # not handed in again is not taken back: an earlier item that nothing made this time is kept as it was
        kept_rows = 0
        for ident, old in sorted(old_items.items()):
            if ident not in self.items:
                self.items[ident] = old
                if old["kind"] in ("row", "measure-row", "objective") and old["state"] == "current":
                    kept_rows += 1
        if kept_rows:
            self.gaps.append({"id": "GAP-recheck", "text": f"{kept_rows} rows rest on a document or a record that was not handed in again: "
                              "they are kept as they were.", "closes": "hand the plan documents in again", "for": "hub"})
        # a retired item never returns
        for ident, item in list(self.items.items()):
            if old_items.get(ident, {}).get("state") == "retired":
                self.items[ident] = {**item, "state": "retired"}
        self.fill_gaps()

    def fill_gaps(self):
        items = self.items
        live = lambda i: i["state"] == "current"
        scoreable = [i for i in items.values() if i["kind"] in ("row", "measure-row", "objective") and live(i)]
        for item in sorted(items.values(), key=lambda i: i["id"]):
            if item["kind"] == "row" and live(item):
                if not [k for k in items.values() if k["kind"] == "found" and k.get("group") == item["id"] and live(k)]:
                    self.gaps.append({"id": _plain_id("GAP-none-", item["id"][4:]),
                                      "text": f"Nothing handed in for {item['id'].split('-', 2)[2]}.",
                                      "closes": "hand in an outcome or issue", "for": "person"})
            elif item["kind"] == "measure-row" and live(item):
                what = item.get("detail")
                if what == "no target":
                    self.gaps.append({"id": _plain_id("GAP-notarget-", item["id"][5:]),
                                      "text": f"{item['id'][5:]} has no target.",
                                      "closes": "hand in a document that gives it one", "for": "person"})
                elif what == "target in words":
                    self.gaps.append({"id": _plain_id("GAP-words-", item["id"][5:]),
                                      "text": f"The target of {item['id'][5:]} is in words: read it beside the value.",
                                      "closes": "a person reads both", "for": "person"})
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
        if any("recorded" in i["text"] for i in self.items.values() if i["kind"] == "found"):
            self.assumed.add("value")
        return [{"id": f"A-{key}", "text": said[key][0], "stands_for": said[key][1]} for key in sorted(self.assumed)]

    def headline(self):
        rows = [i for i in self.items.values() if i["kind"] == "row" and i["state"] == "current"]
        measures = [i for i in self.items.values() if i["kind"] == "measure-row" and i["state"] == "current"]
        objectives = [i for i in self.items.values() if i["kind"] == "objective" and i["state"] == "current"]
        if not rows and not measures and not objectives:
            return "Nothing to score yet: hand in the phase documents that were acted on, then the outcomes and issues; nobody has scored."
        empty = [i for i in rows if not [k for k in self.items.values() if k["kind"] == "found" and k.get("group") == i["id"]
                                         and k["state"] == "current"]]
        parts = f"{len(rows)} rows" + (f", {len(measures)} measures" if measures else "") \
            + (f", {len(objectives)} objective" + ("s" if len(objectives) != 1 else "") if objectives else "")
        if rows and len(empty) == len(rows):
            return f"Nothing was handed in for any of the {len(rows)} rows: a person or an agent must score the blank ledger."
        return (f"Scoring guide, {parts}: a person or an agent scores the blank ledger; {len(empty)} rows have nothing handed in."
                if empty else f"Scoring guide, {parts}: a person or an agent scores the blank ledger; EVAL scores nothing.")


def build(paths, case=None, made_at=None):
    """The guide for some paths: the data, complete and hashed. The text is `render.render(data)`."""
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
        row = {**row, "why": _safe(row["why"])}           # the spine's own reasons may quote what a hostile record says
        key = (row["name"], row["why"])
        if key not in seen:
            seen.add(key)
            unused.append(row)
    data["unused"] = sorted(unused, key=lambda r: (r["name"], r["why"]))
    new, cuts = phasedoc.prepare(data)
    if cuts:
        data["unused"] = sorted(data["unused"] + [{"name": "the guide", "why": f"a text was cut at 400 characters: {cut}", "fault": True}
                                                  for cut in cuts], key=lambda r: (r["name"], r["why"]))
        new, _ = phasedoc.prepare(data)
    if old:
        rows = []
        for row in phasedoc.diff(old, new):
            rows.append({**row, "cause": b.cause.get(row["item"])})
        data["changes"] = [r for r in rows if r["cause"]]
        new, _ = phasedoc.prepare(data)
    return seal(new)


def seal(data):
    """The data with the text this module renders (its own section 3) hashed in."""
    from .render import render_text
    out = {k: v for k, v in data.items() if k not in ("text_sha256", "sha256")}
    out["text_sha256"] = phasedoc.text_hash(render_text(out))
    out = {k: out[k] for k in sorted(out)}
    out["sha256"] = phasedoc.data_hash(out)
    return out
