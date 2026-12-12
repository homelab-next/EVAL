"""What EVAL emits, as library-describe/1, with the `phase` key that 17.7 asks for. It reads no data folder and is public."""

from . import __version__, contract, ledger, scoring
from .spine import phasedoc, registry as registry_module

EX = "examples/cycle1"
GUIDE = f"{EX}/EVAL_20261210T090000Z.md"
LEDGER = f"{EX}/ledger-filled.toml"
PLAN = f"{EX}/PLANS_20261201T090000Z.md"
OUTCOMES = f"{EX}/outcomes"
ISSUES = f"{EX}/issues"
TASKING = f"{EX}/tasking-1.json"
T1 = "2026-12-10T09:00:00Z"
ANSWER = contract.ANSWER

COMMANDS = (
    {"name": "describe", "emits": contract.DESCRIBE, "arguments": ["json"], "action_effect": "read-only",
     "example": ["describe", "--json"]},
    {"name": "catalogue", "emits": contract.CATALOGUE, "arguments": ["json"], "action_effect": "read-only",
     "example": ["catalogue", "--json"]},
    {"name": "get", "emits": ANSWER, "arguments": ["id", "json"], "action_effect": "read-only",
     "example": ["get", "WORD-item-partly", "--json"], "unknown": ["get", "WORD-none-here", "--json"]},
    {"name": "list", "emits": ANSWER, "arguments": ["kind", "query", "json"], "action_effect": "read-only",
     "example": ["list", "--kind", "rule", "--json"]},
    {"name": "gaps", "emits": ANSWER, "arguments": ["json"], "action_effect": "read-only", "example": ["gaps", "--json"]},
    {"name": "phase", "emits": phasedoc.SCHEMA,
     "arguments": ["input", "case", "made-at", "out", "context", "json", "rows-from"], "action_effect": "read-only",
     "example": ["phase", PLAN, OUTCOMES, ISSUES, TASKING, "--case", "C-1", "--made-at", T1, "--json"]},
    {"name": "ledger new", "emits": ANSWER, "arguments": ["guide", "out", "made-at", "json"], "action_effect": "read-only",
     "example": ["ledger", "new", GUIDE, "--json"], "unknown": ["ledger", "new", "no-such-guide.md", "--json"]},
    {"name": "ledger describe", "emits": ANSWER, "arguments": ["json"], "action_effect": "read-only",
     "example": ["ledger", "describe", "--json"]},
    {"name": "check", "emits": ANSWER, "arguments": ["ledger", "guide", "earlier", "plan", "json"], "action_effect": "read-only",
     "example": ["check", LEDGER, GUIDE, "--json"], "unknown": ["check", "no-such-ledger.toml", "--json"]},
    {"name": "outcome new", "emits": ANSWER, "arguments": ["document", "item", "json"], "action_effect": "read-only",
     "example": ["outcome", "new", PLAN, "PLN-0001", "--json"], "unknown": ["outcome", "new", PLAN, "PLN-9999", "--json"]},
    {"name": "issue new", "emits": ANSWER, "arguments": ["document?", "item?", "json"], "action_effect": "read-only",
     "example": ["issue", "new", PLAN, "PLN-0001", "--json"], "unknown": ["issue", "new", PLAN, "PLN-9999", "--json"]},
    {"name": "record check", "emits": ANSWER, "arguments": ["file", "json"], "action_effect": "read-only",
     "example": ["record", "check", f"{OUTCOMES}/outcome-1.toml", "--json"], "unknown": ["record", "check", "no-such-file.toml", "--json"]},
)
TOOLS = (("describe", "describe"), ("phase", "phase"), ("check_ledger", "check"))

SAME = {
    "row": "the same while it concerns the same item of the same library: the ID is the library and the item's ID; the hash moves "
           "only when the plan's wording of the item moves (the item's own hash is kept in its detail, for the ledger; what was handed in for it, and last time's score, are its `beside` rows, "
           "and its lane is where it is listed; neither is in the hash; the intent grade's Intent and Plan are `beside` rows of the row too; its request is the row's own cell and its output is its Outcome and Evidence); a measure on an item of any kind is a measure-row; the change names the plan's item",
    "measure-row": "the same while it concerns the same measure ID of a Strat2Task-style document or of a measure an item carries; "
                   "carries that measure; a value recorded for it is a `beside` row",
    "objective": "the same while it concerns the same objective ID of a Strat2Task-style document",
    "word": "the same word for the same kind of row; reference content, versioned; a legend item",
    "rule": "the same rule number; reference content, versioned; a legend item",
}


def build():
    registry = registry_module.default().find("eval")
    kinds = dict(registry["kinds"])
    return {
        "schema": contract.DESCRIBE, "contract": contract.CONTRACT, "library": contract.TOKEN, "version": __version__,
        "part17_revision": phasedoc.REVISION, "part17_patch": phasedoc.PATCH,
        "title": "Effectiveness, Variances, Assessment, Ledger: how to score what was done against what was planned; "
                 "it scores nothing",
        "schemas": {
            contract.ANSWER: {"private": False, "hash": None, "maps": []},
            contract.CATALOGUE: {"private": False, "hash": {"field": "content_sha256", "without": ["content_sha256", "taken"]},
                                 "maps": []},
            contract.DESCRIBE: {"private": False, "hash": None, "maps": []},
            phasedoc.SCHEMA: {"private": True, "form": "markdown", "hash": {"field": "sha256", "without": ["sha256"]}, "maps": []},
            ledger.SCHEMA: {"private": True, "form": "toml", "hash": None, "maps": []},
            "phase-outcome/1": {"private": True, "form": "toml", "hash": None, "maps": []},
            "phase-issue/1": {"private": True, "form": "toml", "hash": None, "maps": []},
        },
        "commands": [dict(c) for c in COMMANDS],
        "tools": [{"name": f"{contract.TOKEN}_{name}", "command": command} for name, command in TOOLS],
        "vocab": {
            "status": [{"word": "none", "tier": "none", "means": "EVAL's words and rules carry no status of their own"}],
            "status_scope": None, "action_effect": ["read-only"],
            "item_words": [{"word": w, "means": m} for w, m in scoring.WORDS["item"]],
            "measure_words": [{"word": w, "means": m} for w, m in scoring.WORDS["measure"]],
            "objective_words": [{"word": w, "means": m} for w, m in scoring.WORDS["objective"]],
            "intent_words": [{"word": w, "means": m} for w, m in scoring.WORDS["intent"]],
            "rules": [{"id": i, "text": t} for i, t in scoring.RULES],
            "scoring_version": scoring.VERSION,
            "kinds": ["word", "rule"],
        },
        "private_inputs": ["--context", "FAMILY_PRIVATE_DIR"],
        # the private folder: only its eval/ folder is read, only files and folders the operator supplies as phase inputs
        "overlay": {"folder": "eval", "files": ["eval/inputs/"],
                    "adds": "inputs the operator supplies (an earlier ledger, a scorer's notes, outcomes and issues), read like any input; "
                            "nothing else is read, nothing is written",
                    "private": True},
        "exit": {"0": "done, or a ledger that is complete", "1": "a failed check, a form problem in a ledger, or the file exists",
                 "2": "a bad argument or a path that does not exist", "3": "a document made with an input that could not be used "
                 "(phase), or a ledger with only notes (check)"},
        "limits": {"text": phasedoc.TEXT_CAP if hasattr(phasedoc, "TEXT_CAP") else 400, "document_bytes": phasedoc.MAX_BYTES,
                   "record_bytes": 200000, "screen": f"{phasedoc.SCREEN_LINES} lines of at most {phasedoc.SCREEN_WIDTH} characters"},
        "phase": {
            "inputs": ["phase-document", "record", "folder"],
            "item_kinds": list(kinds),
            "kinds": [{"kind": k, "acts": bool(a)} for k, a in (registry.get("acts") or {}).items()] if registry else [],
            "id_shape": kinds,
            "same_thing": dict(SAME),
            "lessons": "none",
            "decisions": "delegable",
            "catalogues": [],
            "siblings": [],
            "reference_content": ["the scoring words and rules, the intent words among them (evallib/data/scoring.toml, versioned)"],
            "case_work": ["phase-document/1 (the guide)", ledger.SCHEMA, "phase-outcome/1", "phase-issue/1", "a text or Markdown file that is no form (carried)",
                          "s2t-tasking/2 and s2t-outcome/1 (read, never written)"],
            "complete_input": "the phase documents that were acted on, an outcome for every item, and the Strat2Task-style "
                              "document that gives the measures and targets",
            "also_takes": "issues; its own earlier guide; an earlier filled ledger; the owner's own text (a line that names an ID of the guide is laid beside that row)",
            "registry_kinds": sorted(registry["kinds"]) if registry else [],
        },
    }
