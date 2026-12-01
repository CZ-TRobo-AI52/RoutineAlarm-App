package com.cztr.routinealarm

import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test

class R52SafeToolExecutorTest {
    @Test fun unknownToolIsDeniedWithoutCallingHandler() {
        var called = false
        val executor = R52SafeToolExecutor(
            emptyMap(), mapOf("danger" to R52ToolHandler { called = true; "ran" }),
            R52ToolExecutionPolicy(setOf("danger"))
        )
        val result = executor.execute(R52PlanStep(description = "try", toolId = "danger"))
        assertFalse(result.success)
        assertFalse(called)
    }

    @Test fun externalSideEffectIsDeniedByDefault() {
        var called = false
        val spec = R52ToolSpec("send_message", "Send a message", R52ToolRisk.EXTERNAL_SIDE_EFFECT, false)
        val executor = R52SafeToolExecutor(
            mapOf(spec.id to spec),
            mapOf(spec.id to R52ToolHandler { called = true; "sent" }),
            R52ToolExecutionPolicy(setOf(spec.id))
        )
        val result = executor.execute(R52PlanStep(description = "send", toolId = spec.id))
        assertFalse(result.success)
        assertFalse(called)
    }

    @Test fun readOnlyAllowlistedToolCanRun() {
        val spec = R52ToolSpec("read_status", "Read status", R52ToolRisk.READ_ONLY)
        val executor = R52SafeToolExecutor(
            mapOf(spec.id to spec),
            mapOf(spec.id to R52ToolHandler { "status-ok" }),
            R52ToolExecutionPolicy(setOf(spec.id))
        )
        val result = executor.execute(R52PlanStep(description = "read", toolId = spec.id))
        assertTrue(result.success)
        assertEquals("status-ok", result.actual)
    }
}
