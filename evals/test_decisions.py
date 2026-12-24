"""Contract and CLI tests on portable synthetic data."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/golden-path/scripts"
sys.path.insert(0, str(SCRIPTS))
from evaluate import evaluate
from render_report import render
from export import outputs


def sample():
    return json.loads((ROOT / "examples/audit.json").read_text(encoding="utf-8"))


def invoke(script, data, *args, cwd=ROOT, success=True):
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *args], cwd=cwd,
                       input=json.dumps(data).encode(), capture_output=True)
    if (p.returncode == 0) != success or b"Traceback" in p.stderr:
        raise AssertionError(p.stderr.decode())
    return p.stdout.decode()


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.item = self.data["items"][0]
        # Exercise earlier checkpoint records without assessment or reference data.
        del self.item["assessment"], self.item["plan"]["reference"]
        self.item.pop("directive")
        self.item["patterns"] = {"A": list("abcdefgh"), "B": ["i", "j"]}
        self.item["plan"]["target"] = "A"
        self.item["recent"] = [{"unit": unit, "commit": "abcdef1", "from": None, "to": "B"}
                               for unit in ("i", "j")]

    def row(self):
        return evaluate(self.data)[0]

    def test_majority_with_new_minority(self):
        r = self.row()
        self.assertEqual((r["choice"], r["total"], r["confidence"]), ("A", 10, "Low"))
        self.assertEqual(r["trend"], {"B": 2})
        self.assertIn("0/2", render(self.data, [r]))

    def test_confirmed_migration(self):
        self.item["directive"] = {"kind": "Migration", "choice": "B", "source": self.item["refs"][2]}
        self.item["plan"]["target"] = "B"
        self.assertEqual(self.row()["choice"], "B")
        self.assertEqual(self.row()["state"], "Recommended")
        self.item["directive"]["source"] = "docs/search.md"
        with self.assertRaises(ValueError):
            self.row()

    def test_revocation_and_deduplication(self):
        self.item["recent"].insert(0, {"unit": "i", "commit": "aaaaaaa", "from": "B", "to": None})
        self.item["recent"].append({"unit": "j", "commit": "bbbbbbb", "from": "A", "to": "B"})
        self.assertEqual(self.row()["trend"], {"B": 1})

    def test_explicit_decision_wins(self):
        self.item["directive"] = {"kind": "User", "choice": "B", "source": self.item["refs"][0]}
        self.item["plan"]["target"] = "B"
        self.assertEqual(self.row()["state"], "Accepted")
        self.item["unsuitable"] = {"B": "Incompatible"}
        with self.assertRaises(ValueError):
            self.row()

    def test_incompatible_majority_and_conflict(self):
        del self.item["plan"]
        self.item["question"] = "B or another option?"
        self.item["unsuitable"] = {"A": "Incompatible runtime"}
        self.assertEqual(self.row()["state"], "Open")
        self.item["unsuitable"] = {}
        self.item["directive"] = {"kind": "Conflict", "choice": None, "source": self.item["refs"][0]}
        self.assertIsNone(self.row()["choice"])
        self.assertNotIn("Export migration tasks", render(self.data, [self.row()]))
        with self.assertRaises(ValueError):
            outputs(self.data, [self.row()], "tasks", ["P01"])

    def test_tie(self):
        self.item["patterns"]["A"] = ["a", "b"]
        del self.item["plan"]
        self.item["question"] = "Prefer A or B?"
        self.assertEqual(self.row()["state"], "Open")

    def test_mixed_and_unknown(self):
        self.item.update(mixed=["x"], unknown=["y"])
        self.assertEqual(self.row()["total"], 11)
        self.item["unknown"].append("x")
        with self.assertRaises(ValueError):
            self.row()

    def test_starter(self):
        self.item.update(patterns={"A": []}, recent=[], directive={
            "kind": "Starter", "choice": "A", "source": "docs/search.md"})
        self.assertEqual(self.row()["state"], "Provisional")
        self.assertNotIn("Adopt and document all", render(self.data, [self.row()]))
        self.item["patterns"]["A"].append("live")
        with self.assertRaises(ValueError):
            self.row()

    def test_rank_and_summary(self):
        self.data["items"] = [dict(copy.deepcopy(self.item), id=f"P0{i}", problem=f"Task {i}",
                                   impact="Low" if i == 1 else "High") for i in range(6, 0, -1)]
        rows = evaluate(self.data)
        self.assertEqual([r["id"] for r in rows], ["P02","P03","P04","P05","P06","P01"])
        short = render(self.data, rows)
        self.assertEqual(short, render(self.data, rows, "summary"))
        self.assertIn("P06", short)
        self.assertIn("**Effort**", render(self.data, rows, "full"))
        self.assertNotIn("**Effort**", short)
        self.assertEqual(short, render(self.data, evaluate(self.data)))

    def test_invalid_records(self):
        for error in [{"id":"../P01"}, {"unit":"a\nb"}, {"recent":[None]}, {"plan":[]},
                      {"refs":["invalid"]}, {"unknown":["a"]}, {"patterns":{"A":["j"], "B":["j"]}},
                      {"directive":{"kind":"Policy","choice":"A","source":"docs/search.md"}},
                      {"plan":dict(self.item["plan"], target="B")}, {"bogus":True}]:
            with self.subTest(error=error), self.assertRaises(ValueError):
                evaluate(dict(self.data, items=[dict(self.item, **error)]))
        with self.assertRaises(ValueError):
            evaluate(dict(self.data, items=[self.item, self.item]))

    def test_cannot_handoff_unaccepted(self):
        with self.assertRaises(ValueError):
            outputs(self.data, [self.row()], "handoff", ["P01"])

    def test_scoped_policy_and_separate_selection(self):
        layout = copy.deepcopy(self.item)
        layout.update(id="P02", problem="Source layout", category="Structure")
        self.item.update(category="Dependency", directive={
            "kind": "Policy", "choice": "B", "source": self.item["refs"][0]})
        self.item["plan"]["target"] = "B"
        self.data["items"].append(layout)
        rows = evaluate(self.data)
        self.assertEqual({r["id"]: r["choice"] for r in rows}, {"P01": "B", "P02": "A"})
        self.assertEqual(list(outputs(self.data, rows, "tasks", ["P02"])), ["P02.md"])
        handoff = outputs(self.data, rows, "handoff", None)["guardrails.md"]
        self.assertIn("P01", handoff)
        self.assertNotIn("P02", handoff)
        self.assertIn("all recommended standards (P02)", render(self.data, rows))


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.item = self.data["items"][0]
        self.plan = self.item["plan"]
        self.item["directive"] = {"kind": "Proposal", "choice": self.plan["target"],
                                  "source": self.item["refs"][2]}
        self.item["assessment"]["finding"] = "Duplication"
        self.item["patterns"] = {"Shared transport": ["orders"], "Separate clients": ["stock", "returns"]}

    def test_minority_needs_individual_acceptance(self):
        rows = evaluate(self.data)
        row = rows[0]
        self.assertEqual((row["choice"], row["confidence"], row["state"]),
                         ("Shared transport", "Low", "Provisional"))
        text = render(self.data, rows)
        self.assertIn("majority uses Separate clients (2/3)", text)
        self.assertIn("Duplication (1)", text)
        self.assertNotIn("Adopt and document all", text)
        self.assertIn("Validate the proposal", text)
        with self.assertRaises(ValueError):
            outputs(self.data, rows, "handoff", ["P01"])
        self.plan["reference"] = None
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_missing_standard_no_invented_adoption(self):
        self.item["assessment"]["finding"] = "Missing standard"
        self.item["patterns"] = {"Shared transport": [], "Local choices": ["orders", "returns"]}
        self.plan["reference"] = None
        self.plan["example"] = "Create services/<name>/client."
        rows = evaluate(self.data)
        text = render(self.data, rows)
        self.assertIn("Missing standard (1)", text)
        self.assertIn("0/2 services", text)
        self.assertIn("**Proposed example**", text)
        self.assertIn("services/&lt;name>/client", text)
        self.assertNotIn("Example to follow", text)
        self.item["assessment"]["finding"] = "Conflict"
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_unverified_reference_or_weak_proposal(self):
        for source in ("docs/search.md", "unknown", self.item["refs"][0], self.item["refs"][2]):
            self.plan["reference"]["source"] = source
            with self.subTest(source=source), self.assertRaises(ValueError):
                evaluate(self.data)
        self.plan["reference"]["source"] = self.item["refs"][3]
        self.item["directive"]["source"] = "docs/search.md"
        with self.assertRaises(ValueError):
            evaluate(self.data)
        self.item["directive"]["source"] = self.item["refs"][2]
        self.item["assessment"]["finding"] = "Other"
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_reference_survives_exports(self):
        data = sample()
        rows = evaluate(data)
        for kind in ("tasks", "guidance", "handoff"):
            text = next(iter(outputs(data, rows, kind, ["P01"]).values()))
            self.assertIn("services/orders/client.py", text)
            self.assertIn("**Avoid copying**", text)
            self.assertIn(self.plan["reference"]["why"], text)
        planning = render(data, rows, "planning")
        self.assertIn(self.item["assessment"]["ambiguity"], planning)
        self.assertIn(self.plan["reference"]["source"], planning)

    def test_starting_point_preserves_every_id_and_menu(self):
        data = sample()
        first = data["items"][0]
        for n in range(2, 8):
            data["items"].append(dict(copy.deepcopy(first), id=f"P0{n}", problem=f"Topic {n}"))
        first["plan"]["effort"] = "Large"
        text = render(data, evaluate(data))
        summary, body = text.split("## Scope and evidence")
        self.assertIn("Suggested first step · P02", summary)
        self.assertNotIn("P01", summary)
        self.assertNotIn("P05", summary)
        for i in range(1, 8):
            self.assertIn(f"| P0{i} |", body)
        self.assertTrue(body.rstrip().endswith("Custom input"))


class OutputTests(unittest.TestCase):
    def test_example_and_contract(self):
        data = sample()
        result = invoke("render_report.py", data)
        self.assertEqual(result, (ROOT / "examples/audit.md").read_text())
        self.assertIn("Unmeasured", result)
        self.assertIn("2/3", result)
        self.assertNotIn("after acceptance", result)
        self.assertEqual(invoke("export.py", data, "handoff", "--all"),
                         (ROOT / "examples/guardrails.md").read_text())
        doc = (SCRIPTS.parent / "references/reports.md").read_text()
        example = json.loads(doc.split("```json")[1].split("```")[0])
        self.assertEqual(evaluate(example)[0]["confidence"], "High")

    def test_empty(self):
        data = dict(sample(), items=[], aligned=[])
        self.assertIn("No changes proposed", render(data, []))
        self.assertTrue(render(data, []).rstrip().endswith("- **6** — Custom input"))

    def test_prompts_follow_findings_and_custom_input_is_last(self):
        data = sample()
        open_item = dict(data["items"][0], id="P02", problem="Layout", question="Choose A or B?")
        del open_item["plan"]
        open_item["directive"] = dict(open_item["directive"], kind="Conflict", choice=None)
        data["items"].insert(0, open_item)
        rows = evaluate(data)
        for mode in ("full", "summary", "auto"):
            report = render(data, rows, mode)
            self.assertLess(report.index("Guardrails handoff readiness"), report.index("Choose A or B?"))
            self.assertLess(report.index("Choose A or B?"), report.index("Available actions"))
            self.assertEqual(report.count("Custom input"), 1)
            self.assertTrue(report.rstrip().endswith("- **6** — Custom input"))
            self.assertNotIn("Custom input", render(data, rows, mode, menu=False))
        planning = render(data, rows, "planning")
        self.assertLess(planning.index("**Verify**"), planning.index("Choose A or B?"))
        self.assertIn("Custom input", planning.splitlines()[-1])

    def test_previews_and_plan_mode(self):
        with tempfile.TemporaryDirectory() as work:
            for kind in ("tasks", "handoff", "guidance"):
                self.assertTrue(invoke("export.py", sample(), kind, "--ids", "P01", cwd=work))
            text = invoke("render_report.py", sample(), "--planning", cwd=work)
            self.assertIn("Shared transport", text)
            self.assertNotIn("Available actions", text)
            self.assertNotIn("Incremental adoption", text)
            self.assertFalse(list(Path(work).iterdir()))

    def test_scope_and_conflicts(self):
        with tempfile.TemporaryDirectory() as work:
            def save(*args, ok=True):
                return invoke("export.py", sample(), *args, "--write", cwd=work, success=ok)
            save("guidance", "--all", ok=False)
            save("tasks", "--ids", "P02", ok=False)
            save("tasks", "--all", "--directory", "../outside", ok=False)
            (Path(work) / "link").symlink_to(work, target_is_directory=True)
            save("tasks", "--all", "--directory", "link", ok=False)
            self.assertIn("Created", save("tasks", "--ids", "P01"))
            self.assertIn("Unchanged", save("tasks", "--all"))
            folder = Path(work) / "tasks/golden-path"
            path = folder / "P01.md"
            path.write_text("custom")
            save("tasks", "--all", ok=False)
            self.assertEqual(path.read_text(), "custom")
            save("report")
            self.assertNotIn("Available actions", (folder / "audit.md").read_text())
            save("handoff", "--all")
            self.assertIn("stock", (folder / "guardrails.md").read_text())
