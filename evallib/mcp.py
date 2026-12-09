"""The read-only MCP server of EVAL: stdio, JSON-RPC 2.0, one JSON object per line.

    python3 -m evallib.mcp

Three tools: `eval_describe`, `eval_phase` (documents and records handed in as objects; the guide's data comes back) and
`eval_check_ledger` (the FORM of a filled ledger). None records anything, writes a file, reads a clock or takes a person's name; a
ledger's `by` is a principal written inside the ledger the caller hands in. Nothing is kept between calls.
"""

import json
import sys
import traceback

from . import __version__, describe, guide, ledger
from .spine import inputs, phasedoc
from .spine.canon import canonical
from .spine.text import TOKEN as PLAIN_TOKEN, is_time

PROTOCOL = "2025-11-25"
SERVER = {"name": "eval", "version": __version__}
MESSAGE_CAP = 4_500_000
TEXT_CAP = 60_000
PARSE_ERROR, INVALID_REQUEST, NO_METHOD, INVALID_PARAMS, INTERNAL = -32700, -32600, -32601, -32602, -32603
MAX_ITEMS = 200


def _tool(name, description, properties, required=()):
    schema = {"type": "object", "properties": properties, "additionalProperties": False}
    if required:
        schema["required"] = list(required)
    return {"name": name, "description": description, "inputSchema": schema,
            "annotations": {"readOnlyHint": True, "openWorldHint": False}}


OBJECTS = {"type": "array", "maxItems": MAX_ITEMS, "items": {"type": "object"}}
TOOL_LIST = [
    _tool("eval_describe", "What EVAL emits: its schemas, commands, words and rules, and the phase key of contract 17.7.", {}),
    _tool("eval_phase", "The scoring guide for the documents and records handed in as objects: returns the guide's data "
          "(phase-document/1). EVAL scores nothing; every score is left for a person or an agent.",
          {"documents": {**OBJECTS, "description": "phase documents, each the whole data object (as the data block holds it)"},
           "records": {**OBJECTS, "description": "records: outcomes, issues, a Strat2Task-style document, an earlier filled ledger"},
           "case": {"type": "string", "maxLength": 100}, "made_at": {"type": "string", "maxLength": 20},
           "rows_from": {"type": "array", "maxItems": 50, "items": {"type": "string", "maxLength": 100},
                         "description": "tokens of the modules whose documents may give rows; none: every document"}}),
    _tool("eval_check_ledger", "The FORM of a filled ledger (eval-ledger/1) as an object: whether it is complete, never whether a "
          "score is right. Give the guide's data to check completeness.",
          {"ledger": {"type": "object"}, "guide": {"type": "object"}, "earlier": {"type": "object"}}, ["ledger"]),
]
TOOL_NAMES = {t["name"] for t in TOOL_LIST}


class ProtocolError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class ToolError(Exception):
    pass


def log(text):
    print(f"eval-mcp: {text}", file=sys.stderr, flush=True)


def clean(text, cap):
    said = "".join(c if c.isprintable() or c == "\n" else " " for c in text[:cap + 1])
    return said[:cap]


def _objects(arguments, key):
    held = arguments.get(key, [])
    if not (isinstance(held, list) and len(held) <= MAX_ITEMS and all(isinstance(x, dict) for x in held)):
        raise ToolError(f"{key} is a list of at most {MAX_ITEMS} objects")
    return held


def run_phase(arguments):
    unknown = set(arguments) - {"documents", "records", "case", "made_at", "rows_from"}
    if unknown:
        raise ToolError(f"unknown argument: {sorted(unknown)[0]}")
    case, made_at = arguments.get("case"), arguments.get("made_at")
    if case is not None and not (isinstance(case, str) and len(case) <= 100):
        raise ToolError("case is a text")
    if made_at is not None and not is_time(made_at):
        raise ToolError("made_at is a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
    tokens = arguments.get("rows_from", [])
    if not (isinstance(tokens, list) and len(tokens) <= 50 and all(isinstance(t, str) and PLAIN_TOKEN.fullmatch(t) for t in tokens)):
        raise ToolError("rows_from is a list of module tokens")
    made = []
    for number, data in enumerate(sorted(_objects(arguments, "documents"), key=lambda d: str(d.get("sha256"))), 1):
        problems = phasedoc.shape_problems(data)
        if problems or data.get("sha256") != phasedoc.data_hash(data):
            raise ToolError(f"document {number} is not a whole phase document: " + (problems[0] if problems else "its hash does not recompute"))
        made.append(inputs.Input(f"document-{number}", "document", data["sha256"], data))
    for number, record in enumerate(_objects(arguments, "records"), 1):
        try:
            raw = canonical(record)
        except ValueError:
            raise ToolError(f"record {number} cannot be read: a floating-point number")
        made.append(inputs._from_value(f"record-{number}.json", raw, record))
    data = guide.build_loaded(inputs.Loaded(made), case, made_at, tokens)
    return data


def run_check(arguments):
    unknown = set(arguments) - {"ledger", "guide", "earlier"}
    if unknown:
        raise ToolError(f"unknown argument: {sorted(unknown)[0]}")
    held = arguments.get("ledger")
    if not isinstance(held, dict):
        raise ToolError("ledger is an object")
    data = arguments.get("guide")
    if data is not None and not (isinstance(data, dict) and data.get("library") == "eval"
                                 and data.get("sha256") == phasedoc.data_hash(data) and not phasedoc.shape_problems(data)):
        raise ToolError("guide is the whole data of a guide of EVAL")
    early = arguments.get("earlier")
    if early is not None and not isinstance(early, dict):
        raise ToolError("earlier is an object")
    problems, notes = ledger.check(held, data, early)
    return {"problems": problems, "notes": notes, "complete": not problems and not notes}


class Server:
    def answer(self, line):
        try:
            message = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError, UnicodeDecodeError):
            return _error(None, PARSE_ERROR, "the line is not valid JSON")
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _error(None, INVALID_REQUEST, "not a JSON-RPC 2.0 message")
        if "method" not in message or "id" not in message:
            return None
        number, method = message["id"], message["method"]
        if not isinstance(method, str):
            return _error(number, INVALID_REQUEST, "method must be a string")
        try:
            params = message.get("params", {})
            if not isinstance(params, dict):
                raise ProtocolError(INVALID_PARAMS, "params must be an object")
            return {"jsonrpc": "2.0", "id": number, "result": self.dispatch(method, params)}
        except ProtocolError as e:
            return _error(number, e.code, str(e))
        except Exception:
            log(traceback.format_exc())
            return _error(number, INTERNAL, "internal error")

    def dispatch(self, method, params):
        if method == "initialize":
            return {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": SERVER}
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": TOOL_LIST}
        if method == "tools/call":
            return self.call(params)
        raise ProtocolError(NO_METHOD, f"unknown method: {clean(method, 80)}")

    def call(self, params):
        name, arguments = params.get("name"), params.get("arguments", {})
        if not isinstance(name, str) or name not in TOOL_NAMES:
            raise ProtocolError(INVALID_PARAMS, f"unknown tool: {clean(str(name), 80)}")
        if not isinstance(arguments, dict):
            raise ProtocolError(INVALID_PARAMS, "arguments must be an object")
        try:
            if name == "eval_describe":
                if arguments:
                    raise ToolError("eval_describe takes no argument")
                structured, text = describe.build(), "EVAL describes itself: see structuredContent"
            elif name == "eval_phase":
                structured = run_phase(arguments)
                text = phasedoc.render(structured)
            else:
                structured = run_check(arguments)
                text = "complete" if structured["complete"] else "\n".join([*structured["problems"], *structured["notes"]])
            return {"content": [{"type": "text", "text": clean(text, TEXT_CAP)}], "structuredContent": structured, "isError": False}
        except ToolError as e:
            return {"content": [{"type": "text", "text": clean(str(e), 600)}], "isError": True,
                    "structuredContent": {"error": clean(str(e), 600)}}
        except Exception:
            log(traceback.format_exc())
            return {"content": [{"type": "text", "text": "an internal fault"}], "isError": True,
                    "structuredContent": {"error": "an internal fault"}}


def _error(number, code, message):
    return {"jsonrpc": "2.0", "id": number, "error": {"code": code, "message": message}}


def serve_loop(server, source, sink):
    for line in source:
        if len(line) > MESSAGE_CAP:
            reply = _error(None, INVALID_REQUEST, "the message is too large")
        elif not line.strip():
            continue
        else:
            reply = server.answer(line)
        if reply is not None:
            sink.write((json.dumps(reply, ensure_ascii=True) + "\n").encode("ascii"))
            sink.flush()


def main(argv=None):
    if argv:
        print("eval-mcp: takes no argument", file=sys.stderr)
        return 2
    try:
        serve_loop(Server(), sys.stdin.buffer, sys.stdout.buffer)
    except BrokenPipeError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
