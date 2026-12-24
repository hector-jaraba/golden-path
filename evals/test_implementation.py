"""Contract checks for behavior-preserving implementation decisions."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/golden-path/scripts"))
from evaluate import evaluate
from export import outputs
from render_report import render


class ImplementationTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/implementation.json").read_text())
        self.item = self.data["items"][0]
        self.behavior = self.item["behavior"]

    def accept(self):
        self.data["sources"].append({"ref":"Guide", "status":"Accepted", "detail":"Use stateLabel."})
        self.item["refs"].append("Guide")
        self.item["directive"] = {"kind":"Policy", "choice":"Reuse stateLabel", "source":"Guide"}

    def test_equivalent_operations_keep_exceptions_and_baseline(self):
        rows = evaluate(self.data)
        self.assertEqual((rows[0]["total"], rows[0]["deviations"]), (3, 1))
        self.assertEqual(rows[0]["choice"], "Reuse stateLabel")
        self.assertEqual(render(self.data, rows), (ROOT / "examples/implementation.md").read_text())
        for mode in ("full", "planning", "summary"):
            text = render(self.data, rows, mode)
            self.assertIn(self.behavior["cases"], text)
            self.assertIn(self.item["exceptions"], text)
        task = outputs(self.data, rows, "tasks", ["P01"])["P01.md"]
        rollout = task.split("## Adoption")[1]
        self.assertLess(rollout.index(self.behavior["cases"]), rollout.index(self.item["plan"]["batches"][0]))
        with self.assertRaises(ValueError):
            outputs(self.data, rows, "handoff", ["P01"])

    def test_rule_exports_preserve_constraints(self):
        self.accept()
        self.item["plan"]["check"] = {"reject":"Receipt duplicates fixed labels.",
                                      "allow":"Overlay resolves caller-supplied entries."}
        rows = evaluate(self.data)
        for action in ("guidance", "handoff", "tasks", "report"):
            body = next(iter(outputs(self.data, rows, action, None).values()))
            for value in (self.behavior["contract"], self.behavior["cases"], self.item["exceptions"]):
                self.assertIn(value, body)
        self.assertIn(self.behavior["cases"], render(self.data, rows, "summary"))
        handoff = outputs(self.data, rows, "handoff", ["P01"])["guardrails.md"]
        self.assertIn("Legacy units** — Receipt", handoff)

    def test_unverified_overrides_majority_and_policy(self):
        self.behavior["status"] = "Unverified"
        plan = self.item.pop("plan")
        self.item["question"] = "Must Receipt honor overrides or use the fixed list?"
        for accepted in (False, True):
            if accepted:
                self.accept()
            rows = evaluate(self.data)
            self.assertEqual((rows[0]["state"], rows[0]["choice"]), ("Open", None))
            for action in ("guidance", "handoff", "tasks"):
                with self.assertRaises(ValueError):
                    outputs(self.data, rows, action, ["P01"])
            report = render(self.data, rows)
            self.assertNotIn("Adopt and document", report)
            self.assertNotIn("Export migration", report)
            self.assertGreater(report.index(self.item["question"]), report.index("Guardrails handoff"))
            self.assertTrue(report.rstrip().endswith("Custom input"))
        self.item["plan"] = plan
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_requires_observed_contract_and_cases(self):
        for value in (None, {}, dict(self.behavior, cases=""), dict(self.behavior, contract=""),
                      dict(self.behavior, status="New"), dict(self.behavior, status="Similar")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                evaluate(dict(self.data, items=[dict(self.item, behavior=value)]))
        for source in self.data["sources"]:
            source["status"] = "Draft"
        self.item["plan"]["reference"] = None
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_initial_implementation_has_no_claim_of_parity(self):
        self.item.update(patterns={"Reuse stateLabel":[]}, excluded=[],
                         directive={"kind":"Starter","source":self.item["refs"][0],"choice":"Reuse stateLabel"})
        self.item["plan"]["reference"] = None
        with self.assertRaises(ValueError):
            evaluate(self.data)
        self.behavior["status"] = "New"
        rows = evaluate(self.data)
        self.assertEqual((rows[0]["state"], rows[0]["total"]), ("Provisional", 0))
        report = render(self.data, rows)
        self.assertNotIn("Capture current behavior", report)
        self.assertIn(self.behavior["cases"], report)
