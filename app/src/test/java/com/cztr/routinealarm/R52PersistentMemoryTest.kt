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
        first.append(
            R52Event(
                type = R52EventType.MODEL_USAGE_RECORDED,
                summary = "R52 model request telemetry: RESPONSE_RECEIVED",
                payload = mapOf(
                    "requestId" to "request-test-1",
                    "modelId" to "gpt-6.2-sol",
                    "promptVersion" to "r52-planner-v2",
                    "inputTokens" to "1200",
                    "cachedInputTokens" to "400",
                    "cacheWriteTokens30m" to "800",
                    "latencyMs" to "42"
                )
            )
        )

        val second = AndroidR52Memory(context, name)
        val event = second.events().single()
        assertEquals(R52EventType.MODEL_USAGE_RECORDED, event.type)
        assertEquals("400", event.payload["cachedInputTokens"])
        assertEquals("r52-planner-v2", event.payload["promptVersion"])
        assertFalse(event.payload.containsKey("prompt"))
        assertFalse(event.payload.containsKey("input"))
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
