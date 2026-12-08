"""The read-only MCP server: three tools, none records anything or takes a person's name; hostile lines never crash it."""
import json
import os
import subprocess
import sys
import unittest

from evallib import describe, guide, ledger, mcp
from evallib.spine import phasedoc
from .support import EXAMPLES, REPO, T1, Base, Case, inproc, tmp

SERVER = mcp.Server()


def call(name, arguments=None, number=1):
    line = json.dumps({"jsonrpc": "2.0", "id": number, "method": "tools/call", "params": {"name": name, "arguments": arguments or {}}})
    return SERVER.answer(line.encode("utf-8"))["result"]


class Tools(Base):
    def test_the_tools_are_read_only_and_none_takes_a_person(self):
        listed = SERVER.answer(b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}')["result"]["tools"]
        self.assertEqual([t["name"] for t in listed], ["eval_describe", "eval_phase", "eval_check_ledger"])
        self.assertEqual({t["name"] for t in listed}, {t["name"] for t in describe.build()["tools"]})
        for tool in listed:
            self.assertIs(tool["annotations"]["readOnlyHint"], True)
            self.assertNotIn("by", tool["inputSchema"]["properties"])
            self.assertFalse({"person", "name", "who", "principal"} & set(tool["inputSchema"]["properties"]))

    def test_describe(self):
        result = call("eval_describe")
        self.assertEqual((result["isError"], result["structuredContent"]), (False, describe.build()))

    def test_phase_takes_documents_as_objects_and_returns_the_guides_data(self):
        c = self.case()
        plan = phasedoc.parse(c.plan)[0]
        from evallib.spine import records
        outcome = records.read(c.outcomes / "outcome-1.toml")[0]
        issue = records.read(c.issues / "issue-1.toml")[0]
        result = call("eval_phase", {"documents": [plan], "records": [outcome, issue], "case": "C-1", "made_at": T1})
        self.assertIs(result["isError"], False)
        data = result["structuredContent"]
        self.assertEqual((data["library"], data["case"], data["made_at"]), ("eval", "C-1", T1))
        rows = [i for i in data["items"] if i["kind"] == "row"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(data["sha256"], phasedoc.data_hash(data))
        self.assertTrue(any(r["label"] == "Outcome" and r["text"] == "done" for i in data["items"] if i["kind"] == "row" for r in i.get("beside", [])))
        self.assertEqual(result["content"][0]["text"][:2], "# ")
        # the same call twice is the same bytes; nothing is kept
        self.assertEqual(call("eval_phase", {"documents": [plan], "records": [outcome, issue], "case": "C-1", "made_at": T1}), result)
        self.assertEqual(len([i for i in call("eval_phase", {"documents": [plan]})["structuredContent"]["items"] if i["kind"] in ("found", "before")]), 0)

    def test_phase_with_nothing_is_a_guide_with_a_gap_and_a_bad_document_is_an_error(self):
        data = call("eval_phase")["structuredContent"]
        self.assertTrue(any(g["id"] == "GAP-input" for g in data["gaps"]))
        bad = call("eval_phase", {"documents": [{"schema": "phase-document/1"}]})
        self.assertIs(bad["isError"], True)
        self.assertIs(call("eval_phase", {"made_at": "tomorrow"})["isError"], True)
        self.assertIs(call("eval_phase", {"surprise": 1})["isError"], True)
        self.assertIs(call("eval_phase", {"documents": "x"})["isError"], True)

    def test_check_ledger(self):
        import tomllib
        guide_data = phasedoc.parse(EXAMPLES / "cycle1" / "EVAL_20261210T090000Z.md")[0]
        filled = tomllib.loads((EXAMPLES / "cycle1" / "ledger-filled.toml").read_text(encoding="utf-8"))
        result = call("eval_check_ledger", {"ledger": filled, "guide": guide_data})
        self.assertEqual(result["structuredContent"], {"problems": [], "notes": [], "complete": True})
        filled["row"][0]["score"] = ""
        result = call("eval_check_ledger", {"ledger": filled, "guide": guide_data})
        self.assertFalse(result["structuredContent"]["complete"])
        self.assertIn("score is blank", result["structuredContent"]["problems"][0])
        self.assertIs(result["isError"], False)
        self.assertIs(call("eval_check_ledger", {})["isError"], True)

    def test_hostile_lines_never_crash_it(self):
        for line in (b"", b"{", b"[]", b'{"jsonrpc":"1.0"}', b'{"jsonrpc":"2.0","id":1}', b'{"jsonrpc":"2.0","id":1,"method":5}',
                     b'{"jsonrpc":"2.0","id":1,"method":"nothing"}', b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":[]}',
                     b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"x"}}',
                     b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"eval_phase","arguments":[]}}', b"\xff\xfe"):
            reply = SERVER.answer(line)
            self.assertTrue(reply is None or "result" in reply or "error" in reply, line)

    def test_over_a_pipe(self):
        asked = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, {"jsonrpc": "2.0", "id": 2, "method": "ping"},
                 {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "eval_describe"}}]
        sent = "".join(json.dumps(one) + "\n" for one in asked).encode()
        done = subprocess.run([sys.executable, "-B", "-m", "evallib.mcp"], input=sent, capture_output=True, cwd=REPO, timeout=120,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO)})
        replies = [json.loads(line) for line in done.stdout.decode().splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2, 3])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "eval")
        self.assertEqual(done.returncode, 0)

    def test_the_server_writes_and_reads_nothing(self):
        text = (REPO / "evallib" / "mcp.py").read_text(encoding="utf-8")
        for word in ("open(", "write_text", "os.environ", "time.time", "datetime", "subprocess"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
