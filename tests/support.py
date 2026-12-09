"""Helpers of the tests: temporary folders that are removed by their exact path, a fresh process of the command, the sibling HUB where
it is beside the repository, and the invented inputs the tests share."""

import atexit
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"
HUB = Path(os.environ["EVAL_HUB"]) if os.environ.get("EVAL_HUB") else REPO.parent / "HUB"   # EVAL_HUB: where the sibling HUB is, when it is not beside the repository
HUB_THERE = (HUB / "hublib" / "lint.py").is_file() and (HUB / "hublib" / "conformance.py").is_file()
REGISTRY = REPO / "evallib" / "spine" / "data" / "registry.toml"
T1, T2 = "2026-12-10T09:00:00Z", "2026-12-17T09:00:00Z"
_made = []


def place():
    return os.environ.get("TMPDIR") or ("/dev/shm" if os.path.isdir("/dev/shm") else None)


def tmp(test=None):
    """A new folder; removed by its exact path when `test` ends (else at the end of the process)."""
    path = Path(tempfile.mkdtemp(dir=place()))
    _made.append(path)
    if test is not None:
        test.addCleanup(release, path)
    return path


def remove(path):
    shutil.rmtree(path, ignore_errors=True)


def release(path):
    remove(path)
    if path in _made:
        _made.remove(path)


atexit.register(lambda: [release(path) for path in list(_made)])


def write(folder, name, value):
    path = Path(folder) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        path.write_bytes(value)
    elif isinstance(value, str):
        path.write_text(value, encoding="utf-8")
    else:
        path.write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")
    return path


def run(argv, env=None, cwd=None):
    """(exit code, stdout, stderr) of a fresh process of the command."""
    base = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO)}
    done = subprocess.run([sys.executable, "-B", "-m", "evallib", *map(str, argv)], capture_output=True, env={**base, **(env or {})},
                          cwd=cwd or REPO, timeout=300)
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def inproc(argv):
    """(exit code, stdout, stderr) of the command run in this process (much faster than a fresh one)."""
    from evallib import cli
    out, err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), io.StringIO()
    with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
        code = cli.main([*map(str, argv)])
    out.flush()
    return code, out.buffer.getvalue().decode("utf-8"), err.getvalue()


def phase(test, args, made_at=T1, case="C-1"):
    """(exit code, the parsed data, the text) of `eval phase ARGS` in this process."""
    code, out, _ = inproc(["phase", *args, "--case", case, "--made-at", made_at, "--json"])
    return code, (json.loads(out) if out.strip().startswith("{") else None), inproc(["phase", *args, "--case", case, "--made-at", made_at])[1]


class Case:
    """A small invented case in a temporary folder: a plan of ten items, outcomes written on the library's own form, issues."""

    TEXTS = [f"Planned item number {n} is carried out." for n in range(1, 11)]

    def __init__(self, test, texts=None, outcomes=(1, 2, 3, 4, 5, 6, 7, 8)):
        from evallib.spine import phasedoc
        self.dir = tmp(test)
        self.texts = list(texts or self.TEXTS)
        items = [phasedoc.new_item(f"PLN-{n:04d}", "item", text, rests_on=[]) for n, text in enumerate(self.texts, 1)]
        data = {"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": "2026-12-01T09:00:00Z", "items": items,
                "headline": "Ten planned items.", "built_from": [], "revised_from": None}
        self.plan_data, _ = phasedoc.prepare(data)
        self.plan = write(self.dir, "PLANS_20261201T090000Z.md", phasedoc.render(self.plan_data))
        self.sha = {i["id"]: i["sha256"] for i in self.plan_data["items"]}
        self.outcomes = self.dir / "outcomes"
        self.outcomes.mkdir()
        for n in outcomes:
            self.outcome(n, "done" if n != 5 else "not-done")
        self.issues = self.dir / "issues"
        self.issues.mkdir()
        self.issue("issue-1.toml", 4, "blocked", "Two approvers were away.")
        self.issue("issue-2.toml", None, "unclear", "The unit of the counts is not agreed.")

    def outcome(self, n, result, what="", by="person:operations-role", evidence=(), sha=None, values=""):
        from evallib.spine import records
        form = records.form("outcome", library="plans", id=f"PLN-{n:04d}", sha256=sha or self.sha[f"PLN-{n:04d}"])
        form = form.replace('result = ""', f'result = "{result}"').replace('what = ""', f'what = "{what}"') \
            .replace('by = "person:"', f'by = "{by}"').replace('made_at = ""', 'made_at = "2026-12-05T10:00:00Z"') \
            .replace("evidence = []", "evidence = [" + ", ".join(f'"{e}"' for e in evidence) + "]")
        return write(self.outcomes, f"outcome-{n}.toml", form + values)

    def issue(self, name, n, kind, what):
        from evallib.spine import records
        kw = {"library": "plans", "id": f"PLN-{n:04d}", "sha256": self.sha[f"PLN-{n:04d}"]} if n else {}
        form = records.form("issue", phase="plans", **kw)
        form = form.replace('kind = ""', f'kind = "{kind}"').replace('what = ""', f'what = "{what}"') \
            .replace('by = "person:"', 'by = "person:operations-role"').replace('made_at = ""', 'made_at = "2026-12-06T10:00:00Z"')
        return write(self.issues, name, form)

    @property
    def inputs(self):
        return [self.plan, self.outcomes, self.issues]


class Base(unittest.TestCase):
    def case(self, **kw):
        return Case(self, **kw)


def revised_plan(case, texts, made_at="2026-12-15T09:00:00Z", retire=()):
    """A later plan document of the case with the given item texts (an item in `retire` is retired). Enough for EVAL to read: the
    plan's own cause rows are not what these tests are about."""
    from evallib.spine import phasedoc
    items = [phasedoc.new_item(f"PLN-{n:04d}", "item", text, state="retired" if f"PLN-{n:04d}" in retire else "current", rests_on=[])
             for n, text in enumerate(texts, 1)]
    data = {"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": made_at, "items": items, "headline": "Revised.",
            "built_from": [], "revised_from": {"name": case.plan.name, "sha256": case.plan_data["sha256"]}}
    new, _ = phasedoc.prepare(data)
    return write(case.dir, phasedoc.file_name("plans", made_at), phasedoc.render(new)), new


def fill_ledger(text, scores, reasons=None):
    """A blank ledger with the given scores ({row id: word}) written in, and a reason where one is wanted."""
    import re
    head, *found = re.split(r"(?m)^(?=\[\[(?:row|objective)\]\])", text)
    out = []
    for block in found:
        row = re.search(r'row = "([^"]+)"', block).group(1)
        if row in scores:
            block = re.sub(r'(?m)^score = ""', f'score = "{scores[row]}"', block, count=1)
            block = re.sub(r'(?m)^reason = ""', f'reason = "{(reasons or {}).get(row, "stated")}"', block, count=1)
            block = re.sub(r'(?m)^intent = ""', 'intent = "cannot tell"', block, count=1)       # the intent grade a scorer must also give
            block = re.sub(r'(?m)^intent_why = ""', 'intent_why = "stated"', block, count=1)
        out.append(block)
    return (head + "".join(out)).replace('by = "person:"', 'by = "person:scoring-lead"').replace('made_at = ""', 'made_at = "2026-12-11T10:00:00Z"')
