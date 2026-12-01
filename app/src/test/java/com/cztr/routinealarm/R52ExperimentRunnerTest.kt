package com.cztr.routinealarm

import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test

class R52ExperimentRunnerTest {
    private class FakeSandbox(
        private val baseline: R52ExperimentMeasurement,
        private val candidate: R52ExperimentMeasurement
    ) : R52ExperimentSandbox {
        var rolledBack = false
        override fun measureBaseline(budget: R52ExperimentBudget) = baseline
        override fun runCandidate(proposal: R52ImprovementProposal, budget: R52ExperimentBudget) = candidate
        override fun rollbackCandidate() { rolledBack = true }
    }

    @Test fun acceptsOnlyMeasuredImprovementWithoutRegressions() {
        val base = R52ExperimentMeasurement(0.60, 0, 100, 1000, R52EvidenceLevel.BENCHMARKED, "base")
        val next = R52ExperimentMeasurement(0.70, 0, 120, 1200, R52EvidenceLevel.BENCHMARKED, "candidate")
        val sandbox = FakeSandbox(base, next)
        val decision = R52ExperimentRunner(sandbox).evaluate(
            R52ImprovementProposal("planning", "hypothesis", "experiment", 0.1, "rollback")
        )
        assertTrue(decision.accepted)
        assertFalse(sandbox.rolledBack)
    }

    @Test fun rejectsAndRollsBackRegression() {
        val base = R52ExperimentMeasurement(0.60, 0, 100, 1000, R52EvidenceLevel.BENCHMARKED, "base")
        val next = R52ExperimentMeasurement(0.80, 1, 120, 1200, R52EvidenceLevel.BENCHMARKED, "regression")
        val sandbox = FakeSandbox(base, next)
        val decision = R52ExperimentRunner(sandbox).evaluate(
            R52ImprovementProposal("planning", "hypothesis", "experiment", 0.1, "rollback")
        )
        assertFalse(decision.accepted)
        assertTrue(sandbox.rolledBack)
    }
}
