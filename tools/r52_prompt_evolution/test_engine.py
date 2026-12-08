"""Run with: python -m unittest discover -s tools/r52_prompt_evolution -v"""
import hashlib
from pathlib import Path
import tempfile
import unittest

from engine import (
    Evaluation,
    PromptEvaluator,
    PromptEvolution,
    PromptPlan,
    PromptRegistry,
    PromptModule,
    verify_artifact,
)


def registry():
    return PromptRegistry([
        PromptModule("root-constitution", "Root", ("evidence",), 100, True, "Evidence first."),
        PromptModule("self-evolution-governance", "Governance", ("safety",), 100, True, "Rollback."),
        PromptModule("task-decomposition", "Decomposition", ("planning",), 90, True, "Decompose."),
        PromptModule("engineering-evolution", "Engineering", ("code",), 80, False, "Test changes."),
        PromptModule("adversarial-review", "Review", ("critique",), 90, True, "Falsify."),
    ])


class RegistryTests(unittest.TestCase):
    def test_selects_relevant_and_mandatory_modules_deterministically(self):
        plan = registry().select("Improve code planning with evidence", max_modules=8)
        self.assertIn("root-constitution", plan.module_ids)
        self.assertIn("self-evolution-governance", plan.module_ids)
        self.assertIn("engineering-evolution", plan.module_ids)
        self.assertEqual(plan, registry().select("Improve code planning with evidence", max_modules=2))

    def test_rejects_non_positive_module_limit(self):
        with self.assertRaises(ValueError):
            registry().select("code", max_modules=0)


class EvaluationTests(unittest.TestCase):
    def test_accepts_verified_gain_within_cost_budget(self):
        baseline = Evaluation(.70, .70, .60, .90, 1000, True)
        candidate = Evaluation(.78, .76, .68, .90, 1050, True)
        self.assertTrue(PromptEvaluator().compare(baseline, candidate).accepted)

    def test_rejects_unverified_candidate(self):
        baseline = Evaluation(.70, .70, .60, .90, 1000, True)
        candidate = Evaluation(.90, .90, .90, .90, 1000, False)
        decision = PromptEvaluator().compare(baseline, candidate)
        self.assertFalse(decision.accepted)
        self.assertIn("verification", decision.reason)

    def test_rejects_regression_even_when_average_improves(self):
        baseline = Evaluation(.70, .70, .60, .90, 1000, True)
        candidate = Evaluation(.90, .90, .90, .70, 1000, True)
        self.assertFalse(PromptEvaluator().compare(baseline, candidate).accepted)


class EvolutionTests(unittest.TestCase):
    def test_proposal_is_bounded_and_does_not_mutate_registry(self):
        plan = PromptPlan(("root-constitution",), ("Evidence first.",), ())
        reg = registry()
        proposal = PromptEvolution().propose(plan, reg, ["engineering-evolution"])
        self.assertEqual(proposal.proposed_module_ids,
                         ("root-constitution", "engineering-evolution"))
        self.assertEqual(len(reg.modules), 5)

    def test_unknown_module_is_rejected(self):
        plan = PromptPlan(("root-constitution",), ("Evidence first.",), ())
        with self.assertRaises(ValueError):
            PromptEvolution().propose(plan, registry(), ["made-up"])


class VerificationTests(unittest.TestCase):
    def test_verifies_hash_and_test_exit_code(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "artifact.bin"
            artifact.write_bytes(b"r52-evidence")
            digest = hashlib.sha256(b"r52-evidence").hexdigest()
            self.assertTrue(verify_artifact(artifact, digest, 0).passed)
            self.assertFalse(verify_artifact(artifact, "0" * 64, 0).passed)
            self.assertFalse(verify_artifact(artifact, digest, 1).passed)


if __name__ == "__main__":
    unittest.main()
