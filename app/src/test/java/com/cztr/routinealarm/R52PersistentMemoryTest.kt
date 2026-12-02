package com.cztr.routinealarm

import android.content.Context
import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment

@RunWith(RobolectricTestRunner::class)
class R52PersistentMemoryTest {
    @Test
    fun modelUsageTelemetrySurvivesRestartWithoutStoringPromptContent() {
        val context: Context = RuntimeEnvironment.getApplication()
        val name = "r52_usage_test_" + System.nanoTime()
        val first = AndroidR52Memory(context, name)
        first.appendModelUsage(
            R52ModelUsageRecord(
                requestId = "request-test-1",
                outcome = "RESPONSE_RECEIVED",
                latencyMs = 42L,
                inputTokens = 1200,
                outputTokens = 20,
                cachedInputTokens = 400,
                cacheWriteTokens = 800,
                cacheWriteTokens30m = 800,
                estimatedCostUsd = 0.00246
            )
        )

        val second = AndroidR52Memory(context, name)
        val record = second.modelUsageRecords().single()
        assertEquals("request-test-1", record.requestId)
        assertEquals("RESPONSE_RECEIVED", record.outcome)
        assertEquals(400, record.cachedInputTokens)
        assertEquals(800, record.cacheWriteTokens30m)
        assertEquals(0.00246, record.estimatedCostUsd!!, 0.000000001)
        assertEquals(0, second.events().size)
        second.clear()
    }

    @Test
    fun eventsAndExperiencesSurviveNewMemoryInstance() {
        val context: Context = RuntimeEnvironment.getApplication()
        val name = "r52_test_" + System.nanoTime()
        val first = AndroidR52Memory(context, name)

        first.append(
            R52Event(
                type = R52EventType.LESSON_LEARNED,
                summary = "persistent lesson",
                payload = mapOf("source" to "test")
            )
        )
        first.remember(
            R52Experience(
                eventId = "e1",
                goalId = "g1",
                expected = "success",
                actual = "partial",
                error = 0.5,
                lesson = "verify"
            )
        )

        val second = AndroidR52Memory(context, name)
        assertEquals("persistent lesson", second.events().single().summary)
        assertEquals("verify", second.experiences().single().lesson)
        second.clear()
    }
}
