"""Tests for the deterministic routing benchmark and module cap."""
import unittest

from benchmark import run_benchmark
from engine import PromptRegistry


class BenchmarkTests(unittest.TestCase):
    def test_direct_routing_beats_mandatory_only_baseline(self):
        report = run_benchmark()
        summary = report["summary"]
        self.assertGreater(
            summary["direct_routing_recall"],
            summary["direct_baseline_recall"],
        )
        self.assertEqual(summary["direct_baseline_recall"], 0.0)

    def test_paraphrase_holdout_is_reported_separately(self):
        report = run_benchmark()
        splits = report["splits"]
        self.assertIn("heldout-paraphrase", splits)
        self.assertGreater(splits["heldout-paraphrase"]["case_count"], 0)
        # Exact-tag routing is expected to expose a measurable paraphrase gap.
        self.assertLess(
            report["summary"]["heldout_paraphrase_routing_recall"],
            report["summary"]["direct_routing_recall"],
        )

    def test_module_limit_is_respected_without_dropping_mandatory_modules(self):
        registry = PromptRegistry.load("tools/r52_prompt_evolution/registry.json")
        mandatory_count = sum(module.always_include for module in registry.modules.values())
        plan = registry.select(
            "research hypothesis experiment benchmark code architecture memory retrieval",
            max_modules=2,
        )
        self.assertGreaterEqual(len(plan.module_ids), mandatory_count)
        self.assertEqual(len(plan.module_ids), mandatory_count)


if __name__ == "__main__":
    unittest.main()
