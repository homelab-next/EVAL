"""The eval command: the scoring guide (`phase`), the blank ledger and the check of a filled one, the outcome and issue forms, the
check of a record, and the family's read-only surface (describe, catalogue, get, list, gaps).

EVAL scores nothing. It takes no action, keeps nothing between calls and reads no clock; the time is always given.
Exit 0 done; 1 a failed check or the file exists; 2 a bad argument or a path that does not exist; 3 a document made with an
input that could not be used (phase), or a ledger with only notes (check).
"""

import argparse
import json
import os
import sys
import traceback
from pathlib import Path

from . import context, contract, describe, guide, ledger, reference
from .spine import inputs, phasedoc, records, registry as registry_module
from .spine.canon import canonical, dumps
from .spine.text import TOKEN as PLAIN_TOKEN, is_time, safe_id

TOKEN = contract.TOKEN
COMMANDS = ("describe", "catalogue", "get", "list", "gaps", "phase", "ledger", "check", "outcome", "issue", "record")


class Unreadable(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, **kw):
        super().__init__(allow_abbrev=False, **kw)

    def error(self, message):
        raise Unreadable(message)


def parser():
    top = Parser(prog=TOKEN, description="EVAL scores nothing: it says how to score what was done against what was planned, "
                                         "prints a blank ledger and checks that a filled one is complete.")
    common = Parser(add_help=False)
    common.add_argument("--json", action="store_true", help="print the library-answer/1 document")
    sub = top.add_subparsers(dest="command", parser_class=Parser, required=True)
    sub.add_parser("describe", parents=[common], help="what the library emits")
    sub.add_parser("catalogue", parents=[common], help="the words and rules as a library-catalogue/1 document")
    sub.add_parser("get", parents=[common], help="one word or rule").add_argument("id")
    many = sub.add_parser("list", parents=[common], help="the words and rules")
    many.add_argument("--kind")
    many.add_argument("--query")
    sub.add_parser("gaps", parents=[common], help="gaps in the reference content (none)")
    sub.add_parser("phase", help="the scoring guide: one Markdown document, every score left blank")
    led = sub.add_parser("ledger", help="the blank ledger").add_subparsers(dest="verb", parser_class=Parser, required=True)
    led.add_parser("describe", parents=[common], help="the shape of eval-ledger/1: every key, every word")
    new = led.add_parser("new", parents=[common], help="print the blank ledger of a guide (eval-ledger/1, TOML)")
    new.add_argument("guide")
    new.add_argument("--out")
    new.add_argument("--made-at")
    chk = sub.add_parser("check", parents=[common], help="the FORM of a filled ledger; never whether a score is right")
    chk.add_argument("ledger")
    chk.add_argument("guide", nargs="?")
    chk.add_argument("--plan", action="append", default=[], metavar="DOCUMENT",
                     help="a phase document that holds the scored items (repeatable): each row's item_sha256 is read against it")
    chk.add_argument("--earlier", help="an earlier version of this ledger: nothing in it may be edited or dropped")
    for name, args in (("outcome", ("document", "item")), ("issue", ("document?", "item?"))):
        grp = sub.add_parser(name, help=f"the {name} form").add_subparsers(dest="verb", parser_class=Parser, required=True)
        one = grp.add_parser("new", parents=[common], help=f"print a blank {name}")
        for arg in args:
            if arg.endswith("?"):
                one.add_argument(arg[:-1], nargs="?")
            else:
                one.add_argument(arg)
    rec = sub.add_parser("record", help="check a filled record").add_subparsers(dest="verb", parser_class=Parser, required=True)
    rec.add_parser("check", parents=[common], help="the form problems of a filled record").add_argument("file")
    return top


def phase_parser():
    ph = Parser(prog=f"{TOKEN} phase", description="The scoring guide: one Markdown document, every score left blank.")
    ph.add_argument("inputs", nargs="*", metavar="INPUT")
    ph.add_argument("--case")
    ph.add_argument("--made-at")
    ph.add_argument("--out")
    ph.add_argument("--context", help="the private folder; only its eval/ folder is read (else FAMILY_PRIVATE_DIR)")
    ph.add_argument("--rows-from", action="append", default=[], metavar="TOKEN",
                    help="rows come only from documents of this module (repeatable); a measure is read from every document")
    ph.add_argument("--json", action="store_true", help="print only the data block, as one canonical line")
    return ph


def _emit(out):
    sys.stdout.flush()
    sys.stdout.buffer.write(out.encode("utf-8"))
    sys.stdout.buffer.flush()


def _fail(command, code, message, as_json, problems=(), nearest=()):
    document = contract.failure(command, code, message, problems=problems, nearest=nearest)
    if as_json:
        _emit(dumps(document))
    else:
        print(f"{TOKEN}: {message}", file=sys.stderr)
        for said in problems:
            print(f"{TOKEN}: {said}", file=sys.stderr)
    return contract.exit_of(document)


def _done(command, data, text, as_json, notes=()):
    document = contract.answer(command, data, notes=notes)
    if as_json:
        _emit(dumps(document))
    else:
        _emit(text)
        for note in notes:
            print(f"{TOKEN}: note: {note}", file=sys.stderr)
    return contract.exit_of(document, incomplete=bool(notes))


def _stop(message):
    print(f"{TOKEN}: {message}", file=sys.stderr)
    return 2


def _document(command, path, as_json):
    """(data, None) of a phase document file, or (None, an exit code) after the failure has been answered."""
    if not Path(path).is_file():
        return None, _fail(command, "bad-input", f"there is no file {safe_id(Path(path).name)}", as_json)
    data, notes = phasedoc.parse(path)
    if data is None:
        return None, _fail(command, "rejected", "the file holds no usable phase document", as_json, problems=notes)
    if data.get("sha256") != phasedoc.data_hash(data):
        return None, _fail(command, "rejected", "the data of the document was edited by hand", as_json,
                           problems=["its hash does not recompute"])
    return data, None


def _phase(args):
    if args.made_at is not None and not is_time(args.made_at):
        return _stop("--made-at is a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
    if args.out and not args.made_at:
        return _stop("--out needs --made-at: the time is given, never read")
    gone = inputs.missing(args.inputs)
    if gone:
        return _stop(f"an input does not exist: {safe_id(Path(gone[0]).name)}")
    if args.out and not Path(args.out).is_dir():
        return _stop("--out is a folder that does not exist")
    tokens = []
    for token in args.rows_from:
        if not PLAIN_TOKEN.fullmatch(token):
            return _stop("--rows-from is the token of a module")
        tokens.append(token)
    overlay = context.load(context.resolve(args.context, os.environ))
    data = guide.build([*args.inputs, *overlay.inputs], args.case, args.made_at, tokens)
    text = phasedoc.render(data)
    code = phasedoc.exit_code(data)
    for said in overlay.notes:
        print(f"{TOKEN}: note: {said}", file=sys.stderr)
    if overlay.notes and code == 0:
        code = 3
    if args.out:
        try:
            name = phasedoc.write(args.out, TOKEN, args.made_at, text)
        except FileExistsError:
            print(f"{TOKEN}: the file exists and is never written over", file=sys.stderr)
            return 1
        except (FileNotFoundError, ValueError):
            return _stop("the folder does not exist or the time is not one")
        if not args.json:
            print(name)
    if args.json:
        _emit(canonical(data).decode("utf-8") + "\n")
    elif not args.out:
        _emit(text)
    return code


def _run(args, as_json):
    command = args.command
    if command == "phase":
        return _phase(args)
    if command == "describe":
        _emit(dumps(describe.build()) if as_json else _describe_text(describe.build()))
        return 0
    if command == "catalogue":
        _emit(dumps(reference.catalogue()))
        return 0
    if command == "get":
        found = reference.get(args.id)
        if found is None:
            return _fail("get", "unknown-id", f"no word or rule {safe_id(args.id)}", as_json,
                         nearest=[e["id"] for e in reference.entries()][:20])
        return _done("get", found, found["id"] + "  " + found["title"] + "\n", as_json)
    if command == "list":
        said = reference.listing(args.kind, args.query)
        return _done("list", said, "".join(f"{e['id']}  {e['kind']}  {e['title']}\n" for e in said["items"])
                     + f"total: {said['total']}\n", as_json)
    if command == "gaps":
        return _done("gaps", {"items": [], "total": 0, "more": 0}, "no gaps: the words and rules are whole\ntotal: 0\n", as_json)
    if command == "ledger" and args.verb == "describe":
        said = ledger.shape()
        return _done("ledger describe", said, json.dumps(said, indent=1, sort_keys=True, ensure_ascii=True) + "\n", as_json)
    if command == "ledger":
        full = "ledger new"
        if args.made_at is not None and not is_time(args.made_at):
            return _fail(full, "bad-input", "--made-at is a real UTC time, YYYY-MM-DDTHH:MM:SSZ", as_json)
        if args.out and not args.made_at:
            return _fail(full, "bad-input", "--out needs --made-at: the time is given, never read", as_json)
        data, stop = _document(full, args.guide, as_json)
        if stop is not None:
            return stop
        if data.get("library") != TOKEN:
            return _fail(full, "bad-input", "the file is not a guide of EVAL", as_json)
        text = ledger.blank(data, args.made_at)
        if args.out:
            try:
                name = ledger.write(args.out, args.made_at, text)
            except FileExistsError:
                return _fail(full, "rejected", "the file exists and is never written over", as_json)
            except (FileNotFoundError, ValueError):
                return _fail(full, "bad-input", "the folder does not exist", as_json)
            return _done(full, {"schema": ledger.SCHEMA, "name": name}, name + "\n", as_json)
        return _done(full, {"schema": ledger.SCHEMA, "text": text}, text, as_json)
    if command == "check":
        for path in (args.ledger, args.guide, args.earlier, *args.plan):
            if path is not None and not Path(path).is_file():
                return _fail("check", "bad-input", f"there is no file {safe_id(Path(path).name)}", as_json)
        problems, notes, unreadable = ledger.check_files(args.ledger, args.guide, args.earlier, args.plan)
        if unreadable:
            return _fail("check", "bad-input", unreadable[0], as_json)
        if problems:
            return _fail("check", "rejected", "the ledger fails its form check", as_json, problems=problems)
        return _done("check", {"problems": [], "notes": notes, "complete": not notes}, "complete\n" if not notes else "no problem\n",
                     as_json, notes=notes)
    if command in ("outcome", "issue"):
        full = f"{command} new"
        ident = getattr(args, "item", None)
        data = None
        if getattr(args, "document", None):
            data, stop = _document(full, args.document, as_json)
            if stop is not None:
                return stop
        item = None
        if ident:
            if data is None:
                return _fail(full, "bad-input", "an item is named in a document: give the document", as_json)
            item = next((i for i in data.get("items", []) if i.get("id") == ident), None)
            if item is None:
                return _fail(full, "unknown-id", f"the document has no item {safe_id(ident)}", as_json,
                             nearest=[i["id"] for i in data.get("items", []) if isinstance(i.get("id"), str)][:20])
        kw = {"library": data.get("library", ""), "id": item["id"], "sha256": item.get("sha256", "")} if item else {}
        if item and command == "outcome":
            kw["acts"] = registry_module.default().acts(data.get("library", ""), item.get("kind")) is not False
        if data is not None:
            kw.update(document=data["sha256"], phase=data.get("library", ""))
        text = records.form(command, **kw)
        return _done(full, {"schema": records.SCHEMAS[command], "text": text}, text, as_json)
    if command == "record":
        full = "record check"
        if not Path(args.file).is_file():
            return _fail(full, "bad-input", f"there is no file {safe_id(Path(args.file).name)}", as_json)
        record, notes = records.read(Path(args.file))
        if record is None:
            return _fail(full, "rejected", "the file holds no readable record", as_json, problems=notes)
        problems = records.problems(record)
        if problems:
            return _fail(full, "rejected", "the record fails its checks", as_json, problems=problems)
        counts, why, _ = records.counts(record)
        said = {"schema": record["schema"], "sha256": records.sha256_of(record), "counts": counts, "problems": []}
        if why:
            said["counts_not_because"] = why
        return _done(full, said, "ok" + ("" if counts else f" (counts for nothing: {why})") + "\n", as_json)
    raise Unreadable(command)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    try:
        if argv and argv[0] == "phase":
            args = phase_parser().parse_intermixed_args(argv[1:])
            args.command = "phase"
        else:
            args = parser().parse_args(argv)
    except Unreadable:
        made_out = next((word for word in argv if word in COMMANDS), "unknown")
        return _fail(made_out, "unknown-argument", f"the command line cannot be read: see {TOKEN} --help", as_json)
    except SystemExit as stop:
        return stop.code or 0
    try:
        return _run(args, getattr(args, "json", False))
    except BrokenPipeError:
        return 0
    except Exception:
        traceback.print_exc(file=sys.stderr)
        return _fail(args.command, "internal", "an internal fault; the detail is on standard error", as_json)


def _describe_text(found):
    lines = [f"{found['library']} {found['version']}: {found['title']}", "commands:"]
    lines += [f"  {TOKEN} {' '.join(c['example'])}" for c in found["commands"]]
    return "\n".join(lines) + "\n"
