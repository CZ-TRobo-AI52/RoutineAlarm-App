package com.cztr.routinealarm

import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test

class R52ClosedLoopTest {
    @Test
    fun successfulActionClosesGoalOnlyAfterEveryPlanStepIsVerified() {
        val core = R52CognitiveCore()
        val loop = R52ClosedLoop(
            core = core,
            executor = R52ActionExecutor { step ->
                R52ActionResult(true, "Executed: " + step.description, 0.0, R52EvidenceLevel.VERIFIED)
            }
        )
        val result = loop.run("Perform a safe test action")
        assertTrue(result.completed)
        assertEquals(4, result.cycles)
        assertEquals(R52Goal.Status.COMPLETED, core.goal(result.goalId)?.status)
        assertEquals(4, core.events().count { it.type == R52EventType.ACTION_EXECUTED })
    }

    @Test
    fun failedActionProducesLearningAndBlocksAfterBoundedRetries() {
        val core = R52CognitiveCore()
        val loop = R52ClosedLoop(
            core = core,
            executor = R52ActionExecutor {
                R52ActionResult(false, "Execution failed", 1.0, R52EvidenceLevel.OBSERVED)
            },
            maxCycles = 2
        )
        val result = loop.run("Perform a failing test action")
        assertFalse(result.completed)
        assertEquals(2, result.cycles)
        assertNotNull(result.blockedReason)
        assertTrue(core.events().any { it.type == R52EventType.ERROR_DETECTED })
        assertTrue(core.events().any { it.type == R52EventType.LESSON_LEARNED })
    }
}
