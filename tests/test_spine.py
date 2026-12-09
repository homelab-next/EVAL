"""The vendored spine is HUB's, unchanged; the contract documents are HUB's; only the standard library is imported."""
import ast
import json
import re
import sys
import tomllib
import unittest

from evallib.spine import phasedoc
from .support import HUB, HUB_THERE, REGISTRY, REPO, inproc, tmp

SPINE = REPO / "evallib" / "spine"
FILES = ("phasedoc.py", "records.py", "inputs.py", "canon.py", "text.py", "danger.py", "registry.py")


def normal(text):
    """A vendored file with its import paths read as HUB writes them."""
    return re.sub(r"from (?:evallib\.spine|hublib)(\.| import)", r"from \1", text)


def HUB_DESCRIBED_PART17():
    """The revision and patch of part 17 that HUB's own spine reports (read from its source, never imported)."""
    text = (HUB / "hublib" / "phasedoc.py").read_text(encoding="utf-8")
    return tuple(int(re.search(rf"^{name}\s*=\s*(\d+)", text, re.M).group(1)) for name in ("REVISION", "PATCH"))


def consistent(ours, theirs, where):
    """What in `ours` is not in `theirs` or differs. A list is CONTAINED in HUB's: a table list is matched by its `token`, a list of
    plain values by each value; HUB may hold more. Nested tables follow the same rule; every other value must be equal."""
    if isinstance(ours, dict) and isinstance(theirs, dict):
        out = []
        for key, value in ours.items():
            out += [f"{where}.{key} is not in HUB's"] if key not in theirs else consistent(value, theirs[key], f"{where}.{key}")
        return out
    if isinstance(ours, list) and isinstance(theirs, list):
        if all(isinstance(v, dict) and "token" in v for v in ours + theirs):
            held = {v["token"]: v for v in theirs}
            out = []
            for v in ours:
                out += [f"{where}[{v['token']}] is not in HUB's"] if v["token"] not in held else consistent(v, held[v["token"]], f"{where}[{v['token']}]")
            return out
        return [f"{where}[{v}] is not in HUB's" for v in ours if v not in theirs]
    return [] if ours == theirs else [f"{where} differs"]


class Spine(unittest.TestCase):
    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_each_vendored_file_equals_hubs(self):
        for name in FILES:
            with self.subTest(name):
                ours = (SPINE / name).read_text(encoding="utf-8")
                theirs = (HUB / "hublib" / name).read_text(encoding="utf-8")
                self.assertEqual(normal(ours), normal(theirs))

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_contract_17_is_hubs_while_both_report_the_same_revision_and_patch(self):
        """HUB's rule (docs/adopting.md, section 10): equal while the two report the same `part17_revision` and `part17_patch`."""
        theirs = HUB_DESCRIBED_PART17()
        if theirs != (phasedoc.REVISION, phasedoc.PATCH):
            self.skipTest(f"HUB reports part 17 revision {theirs[0]} patch {theirs[1]}; this copy is {phasedoc.REVISION} patch {phasedoc.PATCH}")
        self.assertEqual((REPO / "docs" / "contract-17.md").read_bytes(), (HUB / "docs" / "contract-17.md").read_bytes())

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_the_registry_is_a_consistent_part_of_hubs(self):
        """Every entry this copy holds equals HUB's entry; HUB may hold more. An entry HUB lacks, or one that differs, fails."""
        ours = tomllib.loads((SPINE / "data" / "registry.toml").read_text(encoding="utf-8"))
        theirs = tomllib.loads((HUB / "hublib" / "data" / "registry.toml").read_text(encoding="utf-8"))
        self.assertEqual(consistent(ours, theirs, "registry"), [])

    def test_consistent_names_an_entry_hub_lacks_and_one_that_differs(self):
        self.assertEqual(consistent({"a": 1, "m": [{"token": "x", "k": 1}]}, {"a": 1, "b": 2, "m": [{"token": "x", "k": 1}, {"token": "y"}]}, "r"), [])
        self.assertEqual(consistent({"a": 1}, {"a": 2}, "r"), ["r.a differs"])
        self.assertEqual(consistent({"a": 1}, {}, "r"), ["r.a is not in HUB's"])
        self.assertEqual(consistent({"m": [{"token": "z"}]}, {"m": [{"token": "x"}]}, "r"), ["r.m[z] is not in HUB's"])
        self.assertEqual(consistent({"s": ["a", "b"]}, {"s": ["a", "b", "c"]}, "r"), [])
        self.assertEqual(consistent({"s": ["a"]}, {"s": []}, "r"), ["r.s[a] is not in HUB's"])

    @unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
    def test_a_doctored_copy_of_the_registry_is_judged_by_the_rule(self):
        """The check is real: a copy with a list item HUB lacks and one with a changed plain value each fail; a copy whose list is
        shorter than HUB's passes."""
        theirs = tomllib.loads((HUB / "hublib" / "data" / "registry.toml").read_text(encoding="utf-8"))
        text = REGISTRY.read_text(encoding="utf-8")
        cases = {
            "item": ('schemas = ["eval-ledger/1"]', 'schemas = ["eval-ledger/1", "zzz-not-in-hub/1"]', "is not in HUB's"),
            "differs": ('package = "evallib"', 'package = "evallib-other"', "differs"),
            "shorter": ('schemas = ["improvement/1", ', 'schemas = [', None),
        }
        folder = tmp(self)
        for name, (old, new, said) in cases.items():
            with self.subTest(name):
                self.assertEqual(text.count(old), 1, old)
                doctored = text.replace(old, new)
                self.assertNotEqual(doctored, text)
                path = folder / f"{name}.toml"
                path.write_text(doctored, encoding="utf-8")
                found = consistent(tomllib.loads(path.read_text(encoding="utf-8")), theirs, "registry")
                if said is None:
                    self.assertEqual(found, [])
                else:
                    self.assertTrue(found and all(said in line for line in found), found)

    def test_the_contract_text_of_hub_is_not_copied(self):
        self.assertFalse((REPO / "docs" / "contract.md").exists())
        self.assertIn("docs/phase-spec.md", (REPO / "docs" / "notes.md").read_text(encoding="utf-8"))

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
        self.assertEqual((said["part17_revision"], said["part17_patch"]), (6, 0))
        self.assertEqual((phasedoc.REVISION, phasedoc.PATCH), (6, 0))
        self.assertIn("revision 6", (REPO / "docs" / "contract-17.md").read_text(encoding="utf-8").split("\n")[2])

    def test_the_spine_is_present_and_used(self):
        for name in FILES:
            self.assertTrue((SPINE / name).is_file(), name)
        self.assertTrue((REPO / "docs" / "contract-17.md").is_file())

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
