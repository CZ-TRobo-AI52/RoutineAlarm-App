package com.cztr.routinealarm

import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test

class R52CognitiveCoreTest {
    @Test
    fun unknownTaskCreatesGoalAndPlan() {
        val core = R52CognitiveCore()
        val plan = core.acceptTask("Learn an unfamiliar data format")
        assertTrue(plan.steps.size >= 3)
        assertTrue(core.snapshot().self.activeGoalIds.isNotEmpty())
        assertEquals(R52EventType.PLAN_CREATED, core.events().last().type)
    }

    @Test
    fun capabilityGapAndImprovementProposalAreEvidenceDriven() {
        val core = R52CognitiveCore()
        core.applyBenchmark(
            R52BenchmarkResult(
                capabilityId = "coding",
                score = 0.40,
                evidence = R52EvidenceLevel.BENCHMARKED,
                passed = false,
                details = "Baseline failed"
            )
        )
        val gap = core.identifyGaps(
            listOf(R52CapabilityRequirement("coding", 0.80))
        )
        assertEquals(1, gap.size)
        assertEquals(0.40, gap.single().deficit, 0.0001)
        assertNotNull(
            core.proposeImprovement(R52CapabilityRequirement("coding", 0.80))
        )
    }

    @Test
    fun predictionErrorProducesLearningAndErrorEvents() {
        val core = R52CognitiveCore()
        val plan = core.acceptTask("Solve a novel task")
        core.recordOutcome(
            goalId = plan.goalId,
            expected = "success",
            actual = "partial failure",
            error = 0.7,
            lesson = "Verify assumptions before execution.",
            transferableCapabilities = listOf("planning")
        )
        val types = core.events().map { it.type }
        assertTrue(R52EventType.LESSON_LEARNED in types)
        assertTrue(R52EventType.ERROR_DETECTED in types)
    }

    @Test
    fun conflictResolverPrefersEvidence() {
        val resolver = R52ConflictResolver()
        val decision = resolver.resolve(
            listOf(
                R52AgentOpinion(R52AgentRole.BUILDER, "ship it", 0.99),
                R52AgentOpinion(R52AgentRole.VERIFIER, "reject", 0.70, listOf("test failed"))
            )
        )
        assertEquals(R52AgentRole.VERIFIER, decision.selected?.role)
    }
}
