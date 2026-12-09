"""The vendored spine is HUB's, unchanged; the contract documents are HUB's; only the standard library is imported."""
import ast
import json
import re
import sys
import tomllib
import unittest

from evallib.spine import phasedoc
from .support import HUB, HUB_THERE, REPO, inproc

SPINE = REPO / "evallib" / "spine"
FILES = ("phasedoc.py", "records.py", "inputs.py", "canon.py", "text.py", "danger.py", "registry.py")


def normal(text):
    """A vendored file with its import paths read as HUB writes them."""
    return re.sub(r"from (?:evallib\.spine|hublib)(\.| import)", r"from \1", text)


class Spine(unittest.TestCase):
    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_each_vendored_file_equals_hubs(self):
        for name in FILES:
            with self.subTest(name):
                ours = (SPINE / name).read_text(encoding="utf-8")
                theirs = (HUB / "hublib" / name).read_text(encoding="utf-8")
                self.assertEqual(normal(ours), normal(theirs))

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_the_contract_documents_are_hubs(self):
        for name in ("contract.md", "contract-17.md"):
            with self.subTest(name):
                self.assertEqual((REPO / "docs" / name).read_bytes(), (HUB / "docs" / name).read_bytes())

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_the_registry_is_hubs_unchanged(self):
        """EVAL's kinds and `eval-ledger/1` are in HUB's registry now: EVAL ships HUB's file, with no workaround of its own."""
        self.assertEqual((SPINE / "data" / "registry.toml").read_bytes(), (HUB / "hublib" / "data" / "registry.toml").read_bytes())

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_describes_phase_block_equals_hubs_registry_entry_for_eval(self):
        theirs = next(m for m in tomllib.loads((HUB / "hublib" / "data" / "registry.toml").read_text(encoding="utf-8"))["module"]
                      if m["token"] == "eval")
        said = json.loads(inproc(["describe", "--json"])[1])
        self.assertEqual(said["phase"]["item_kinds"], list(theirs["kinds"]))
        self.assertEqual(said["phase"]["kinds"], [{"kind": k, "acts": a} for k, a in theirs["acts"].items()])   # E2: HUB's own flags
        self.assertEqual(said["phase"]["kinds"], [{"kind": k, "acts": False} for k in theirs["kinds"]])         # EVAL's own kinds are no work
        self.assertEqual(said["phase"]["id_shape"], theirs["kinds"])
        self.assertEqual(said["phase"]["registry_kinds"], sorted(theirs["kinds"]))
        for schema in theirs["schemas"]:
            self.assertIn(schema, said["schemas"])
        self.assertEqual((theirs["package"], theirs["command"]), ("evallib", "eval"))

    def test_describe_pins_the_revision_of_part_17(self):
        said = json.loads(inproc(["describe", "--json"])[1])
        self.assertEqual((said["part17_revision"], said["part17_patch"]), (5, 1))
        self.assertEqual((phasedoc.REVISION, phasedoc.PATCH), (5, 1))
        self.assertIn("revision 5", (REPO / "docs" / "contract-17.md").read_text(encoding="utf-8").split("\n")[2])

    def test_the_spine_is_present_and_used(self):
        for name in FILES:
            self.assertTrue((SPINE / name).is_file(), name)
        self.assertTrue((REPO / "docs" / "contract-17.md").is_file())
        self.assertTrue((REPO / "docs" / "contract.md").is_file())

    def test_only_the_standard_library_and_the_package_are_imported(self):
        std = set(sys.stdlib_module_names)
        for path in sorted((REPO / "evallib").rglob("*.py")) + sorted((REPO / "tests").glob("*.py")) + [REPO / "examples" / "make.py"]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) and node.level == 0 else []
                for name in names:
                    with self.subTest(f"{path.name}: {name}"):
                        self.assertTrue(name.split(".")[0] in std or name.split(".")[0] in ("evallib", "tests", "hublib"), name)

    def test_the_registry_the_spine_reads_is_evals(self):
        from evallib.spine import registry
        module = registry.default().find("eval")
        self.assertEqual(module["package"], "evallib")
        self.assertEqual(module["status"], "built")
        self.assertEqual(set(module["kinds"]), {"row", "measure-row", "objective", "word", "rule"})   # HUB dropped `before` in revision 4


if __name__ == "__main__":
    unittest.main()
