package com.cztr.routinealarm

import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test

class R52ClosedLoopTest {
    @Test
    fun successfulActionClosesGoalWithVerification() {
        val core = R52CognitiveCore()
        val loop = R52ClosedLoop(
            core = core,
            executor = R52ActionExecutor { step ->
                R52ActionResult(
                    success = true,
                    actual = "Executed: " + step.description,
                    error = 0.0,
                    evidence = R52EvidenceLevel.TESTED
                )
            }
        )

        val result = loop.run("Perform a safe test action")

        assertTrue(result.completed)
        assertEquals(1, result.cycles)
        assertTrue(core.events().any { it.type == R52EventType.ACTION_EXECUTED })
        assertEquals(R52Goal.Status.COMPLETED, core.goal(result.goalId)?.status)
    }

    @Test
    fun failedActionProducesLearningAndBlocksAfterBoundedRetries() {
        val core = R52CognitiveCore()
        val loop = R52ClosedLoop(
            core = core,
            executor = R52ActionExecutor {
                R52ActionResult(
                    success = false,
                    actual = "Execution failed",
                    error = 1.0,
                    evidence = R52EvidenceLevel.OBSERVED
                )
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
