"""Portable coverage, continuation and measurement scenarios."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/golden-path/scripts"
sys.path.insert(0, str(SCRIPTS))
from survey import profile, resume
from evaluate import DIMENSIONS, evaluate, progress
from export import outputs
from render_report import render


def record(inv):
    return {"schema": 2, "scope": "All units", "sources": [], "items": [], "aligned": [],
            "limits": "Only local evidence",
            "coverage": {"inventory": inv, "kind": "Monorepo", "mode": "Broad",
                         "basis": "Independent units built together.", "checks": {}, "remaining": []}}


class SurveyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def create(self, name, body=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)

    def cli(self, *args, data=None, success=True):
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / args[0]), *args[1:]], cwd=self.root,
                           input=json.dumps(data), capture_output=True, text=True)
        self.assertEqual(p.returncode == 0, success, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout if success else p.stderr

    def test_inventory_and_signals(self):
        for i in range(52):
            area = f"groups/{i:02}"
            self.create(area + "/boundary")
            self.create(area + ("/inside/specimen" if i < 50 else "/beside/specimen"),
                        "first first second" if i == 51 else "first")
        self.create("shared")
        self.create("groups/00/inner/boundary")
        self.create("groups/00/inner/inside/specimen", "second")
        self.assertEqual(profile(self.root)["shape"], "Repeated layout candidate")
        args = ["survey.py", "--marker", "boundary"]
        p = json.loads(self.cli(*args, "--include", "specimen", "--signal", "first", "--signal", "second"))
        self.assertEqual(p["inventory"]["areas"], 54)
        self.assertEqual(p["inventory"]["batches"], 3)
        counts = {r["name"]: r["count"] for r in p["child_folders"]["rows"]}
        self.assertEqual(counts["inside"], 51)
        self.assertEqual(counts["beside"], 2)
        self.assertEqual(p["signals"]["scanned"], 53)
        self.assertEqual(p["signals"]["matches"]["first"]["files"], 52)
        self.assertEqual(p["signals"]["matches"]["second"]["areas"], 2)
        pages = [profile(self.root, ["boundary"], batch=i)["paths_by_area"] for i in (1, 2, 3)]
        self.assertEqual(pages[0]["."], ["shared"])
        self.assertIn("groups/00/inner/inside/specimen", pages[0]["groups/00/inner"])
        names = [name for page in pages for group in page.values() for name in group]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 107)
        self.assertIn("matched no files", self.cli("survey.py", "--marker", "absent", success=False))
        self.cli("survey.py", "--signal", "first", success=False)

    def test_empty_and_oversized(self):
        inv = profile(self.root)["inventory"]
        self.assertEqual(inv["files"], 0)
        data = record(inv)
        data["coverage"]["kind"] = "Greenfield"
        self.assertIn("No files inventoried", render(data, evaluate(data)))
        for i in range(403):
            self.create(f"group/{i:03}")
        result = profile(self.root, roots=["group"], batch=3)
        self.assertEqual(len(result["paths_by_area"]["group"]), 3)
        self.assertLess(len(json.dumps(profile(self.root))), 1500)
        self.cli("survey.py", "--batch", "4", success=False)

    def test_bare_start_profiles_without_writes(self):
        self.assertEqual(json.loads(self.cli("survey.py"))["action"], "Check project intent")
        self.assertEqual(list(self.root.iterdir()), [])
        self.create("brief")
        result = json.loads(self.cli("survey.py"))
        self.assertEqual(result["action"], "Review")
        self.assertEqual(result["paths_by_area"], {".": ["brief"]})
        for i in range(3):
            self.create(f"group-{i}/unit")
        self.assertEqual(json.loads(self.cli("survey.py"))["action"], "Map areas")
        self.assertFalse((self.root / "tasks").exists())

    def test_bare_start_resumes_only_applicable_broad_checkpoint(self):
        for i in range(26):
            self.create(f"group-{i:02}/unit")
        data = record(profile(self.root, ["unit"])["inventory"])
        data["coverage"]["checks"] = {name: {"through": 1, "evidence": "Verified batch one"}
                                      for name in DIMENSIONS}
        self.cli("export.py", "checkpoint", "--write", data=data)
        data["coverage"]["mode"] = "Targeted"
        self.cli("export.py", "checkpoint", "--write", data=data)
        self.create("tasks/golden-path/checkpoint-0000000000000000.json", "invalid")
        result = json.loads(self.cli("survey.py"))
        self.assertEqual(result["action"], "Resume")
        self.assertEqual(result["paths_by_area"], {"group-25": ["group-25/unit"]})
        self.assertEqual(json.loads((self.root / result["checkpoint"]).read_text())["coverage"]["mode"], "Broad")
        self.assertEqual(json.loads(self.cli("survey.py", "--fresh"))["action"], "Map areas")
        self.create("group-25/unit", "modified")
        changed = json.loads(self.cli("survey.py"))
        self.assertEqual(changed["action"], "Map areas")
        self.assertNotIn("checkpoint", changed)
        self.assertTrue(any("Reassess" in s for s in changed["limits"]))

    def test_bare_start_skips_completed_and_linked_checkpoints(self):
        self.create("entry")
        data = record(profile(self.root)["inventory"])
        data["coverage"]["checks"] = {name: {"through": 1, "evidence": "Reviewed entry"}
                                      for name in DIMENSIONS}
        self.cli("export.py", "checkpoint", "--write", data=data)
        self.assertEqual(json.loads(self.cli("survey.py"))["action"], "Review")
        data["coverage"]["checks"] = {}
        name, body = next(iter(outputs(data, [], "checkpoint", None).items()))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / name
            path.write_text(body)
            (self.root / "tasks/golden-path" / name).symlink_to(path)
            self.assertEqual(json.loads(self.cli("survey.py"))["action"], "Review")

    def test_progress_and_resume(self):
        for i in range(26):
            self.create(f"unit-{i:02}/boundary")
        data = record(profile(self.root, ["boundary"])["inventory"])
        coverage = data["coverage"]
        checks = coverage["checks"]
        for dim in DIMENSIONS:
            checks[dim] = {"through": 2, "evidence": "Compared both groups"}
        del checks["Mocking and isolation"]
        self.assertEqual(progress(data)["next"], "Mocking and isolation · batch 1 of 2")
        for mode in ("full", "summary", "planning"):
            report = render(data, evaluate(data), mode)
            self.assertIn("Partial audit", report)
            self.assertIn("Several runs", report)
            self.assertIn("**Continue**", report)
            self.assertIn("Custom input", report.splitlines()[-1])
        checks["Mocking and isolation"] = {"through": 1, "evidence": "Compared first batch"}
        checkpoint = self.cli("export.py", "checkpoint", data=data)
        self.assertEqual(json.loads(checkpoint), data)
        self.assertFalse((self.root / "tasks").exists())
        self.cli("export.py", "checkpoint", "--write", data=data)
        self.assertIn("Unchanged", self.cli("export.py", "checkpoint", "--write", data=data))
        fresh = json.loads(self.cli("survey.py", "--resume", data=json.loads(checkpoint)))
        self.assertEqual(fresh["paths_by_area"], {"unit-25": ["unit-25/boundary"]})
        checks["Mocking and isolation"]["through"] = 2
        coverage["remaining"] = ["Review missing scope"]
        self.assertIn("Verify outstanding evidence", resume(self.root, data)["next"])
        self.assertIn("Review missing scope", render(data, evaluate(data)))
        coverage["remaining"] = []
        self.assertIsNone(resume(self.root, data)["next"])
        self.assertNotIn("**Continue**", render(data, evaluate(data)))
        self.create("unit-00/boundary", "changed content")
        self.assertIn("Inventory changed", self.cli("survey.py", "--resume", data=data, success=False))

    def test_resume_earlier_broad_record_at_implementation_review(self):
        for i in range(26):
            self.create(f"unit-{i:02}/boundary")
        data = record(profile(self.root, ["boundary"])["inventory"])
        checks = data["coverage"]["checks"]
        dimension = "Code implementation patterns"
        for name in DIMENSIONS:
            if name != dimension:
                checks[name] = {"through": 2, "evidence": "Reviewed both batches"}
        self.assertEqual(len(checks), 7)
        self.cli("export.py", "checkpoint", "--write", data=data)
        result = json.loads(self.cli("survey.py"))
        self.assertEqual(result["action"], "Resume")
        self.assertEqual(result["next"], dimension + " · batch 1 of 2")
        self.assertEqual(len(result["paths_by_area"]), 25)
        checks[dimension] = {"through": 1, "evidence": "Compared fixed mappings in the first batch"}
        result = resume(self.root, data)
        self.assertEqual(result["next"], dimension + " · batch 2 of 2")
        self.assertEqual(list(result["paths_by_area"]), ["unit-25"])
        checks[dimension]["through"] = 2
        self.assertIsNone(progress(data)["next"])

    def test_reject_invalid_coverage(self):
        self.create("entry")
        data = record(profile(self.root)["inventory"])
        for bad in ({"through":2,"evidence":"Too large"}, {"through":True,"evidence":"Invalid"},
                    {"skip":""}, {}, None):
            data["coverage"]["checks"]["Folder layout"] = bad
            with self.assertRaises(ValueError):
                evaluate(data)
        data["coverage"]["checks"] = {name: {"skip":"No evidence"} for name in DIMENSIONS}
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_scoped_audit_and_legacy(self):
        self.create("entry")
        data = record(profile(self.root)["inventory"])
        data["coverage"].update(mode="Targeted", checks={"Placement":{"through":1,"evidence":"Inspected entry"}})
        self.assertIsNone(progress(data)["next"])
        data["schema"] = 1
        del data["coverage"]
        self.assertIn("Unmeasured", render(data, evaluate(data)))
        with self.assertRaises(ValueError):
            outputs(data, [], "checkpoint", None)

    def test_partial_example_and_read_only_actions(self):
        examples = SCRIPTS.parents[2] / "examples"
        data = json.loads((examples / "partial.json").read_text())
        self.assertEqual(self.cli("render_report.py", data=data), (examples / "partial.md").read_text())
        text = self.cli("render_report.py", "--read-only", data=data)
        self.assertIn("**Continue**", text)
        self.assertTrue(text.rstrip().endswith("Custom input"))
        self.assertNotIn("Export", text)
        self.assertNotIn("Choose standards", text)
        data["items"][0].pop("directive")
        self.assertEqual(evaluate(data)[0]["confidence"], "Low")
        for check in data["coverage"]["checks"].values():
            check["through"] = 2
        data["coverage"]["remaining"] = []
        self.assertIsNone(progress(data)["next"])
        data["items"][0]["unknown"] = ["09"]
        self.assertIn("unexamined", progress(data)["next"])
