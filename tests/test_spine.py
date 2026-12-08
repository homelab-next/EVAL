"""The vendored spine is HUB's, unchanged; the contract documents are HUB's; only the standard library is imported."""
import ast
import re
import sys
import tomllib
import unittest

from .support import HUB, HUB_THERE, REPO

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
    def test_the_registry_differs_from_hubs_only_in_the_eval_module(self):
        ours = tomllib.loads((SPINE / "data" / "registry.toml").read_text(encoding="utf-8"))["module"]
        theirs = tomllib.loads((HUB / "hublib" / "data" / "registry.toml").read_text(encoding="utf-8"))["module"]
        self.assertEqual([m["token"] for m in ours], [m["token"] for m in theirs])
        for mine, hub in zip(ours, theirs):
            if mine["token"] != "eval":
                self.assertEqual(mine, hub)
        eval_ours = next(m for m in ours if m["token"] == "eval")
        self.assertIn("eval-ledger/1", eval_ours["schemas"])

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
        self.assertEqual(set(module["kinds"]), {"row", "measure-row", "objective", "word", "rule", "found", "before"})


if __name__ == "__main__":
    unittest.main()
