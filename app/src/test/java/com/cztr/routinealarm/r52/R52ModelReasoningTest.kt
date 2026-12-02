package com.cztr.routinealarm.r52

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [31])
class R52ModelReasoningTest {
    @Test
    fun usageTrackerSeparatesCacheReadsAndWrites() {
        val records = mutableListOf<R52ModelUsageRecord>()
        val tracker = R52ModelUsageTracker(modelId = "gpt-6.2-sol") { records += it }
        tracker.recordUsage(
            JSONObject(
                """{
                  "input_tokens": 1200,
                  "output_tokens": 42,
                  "input_tokens_details": {
                    "cached_tokens": 400,
                    "cache_write_tokens": 300,
                    "cache_write_tokens_details": {
                      "ttl_30m_tokens": 200,
                      "ttl_12h_tokens": 100
                    }
                  }
                }"""),
            latencyMs = 23L
        )

        val snapshot = tracker.snapshot()
        assertEquals(1, snapshot.calls)
        assertEquals(1200, snapshot.inputTokens)
        assertEquals(42, snapshot.outputTokens)
        assertEquals(400, snapshot.cachedInputTokens)
        assertEquals(300, snapshot.cacheWriteTokens)
        assertEquals(200, snapshot.cacheWriteTokens30m)
        assertEquals(100, snapshot.cacheWriteTokens12h)
        assertEquals(1.0 / 3.0, snapshot.cacheHitRate, 0.000001)
        assertEquals(23L, snapshot.totalLatencyMs)
        assertEquals(0.00246, snapshot.estimatedCostUsd!!, 0.000000001)
        assertEquals(0.00246, records.single().estimatedCostUsd!!, 0.000000001)
        assertEquals("RESPONSE_RECEIVED", records.single().outcome)
        assertEquals(1200, records.single().inputTokens)
    }

    @Test
    fun usageTrackerHandlesMissingUsageAndTransportFailures() {
        val records = mutableListOf<R52ModelUsageRecord>()
        val tracker = R52ModelUsageTracker { records += it }
        tracker.recordUsage(null)
        tracker.recordFailure(latencyMs = 7L)

        val snapshot = tracker.snapshot()
        assertEquals(2, snapshot.calls)
        assertEquals(1, snapshot.failedCalls)
        assertEquals(0, snapshot.inputTokens)
        assertEquals(7L, snapshot.totalLatencyMs)
        assertEquals(listOf("RESPONSE_RECEIVED", "TRANSPORT_FAILED"), records.map { it.outcome })
    }

    @Test
    fun adapterPlacesStableDeveloperPrefixBeforeDynamicUserContext() {
        var captured: JSONObject? = null
        val response = JSONObject(
            """{
              "status": "completed",
              "output": [{
                "type": "message",
                "content": [{
                  "type": "output_text",
                  "text": "{\"rationale\":\"Read-only plan\",\"confidence\":0.9,\"steps\":[{\"description\":\"Inspect state\",\"tool_id\":\"r52.audit.read\",\"arguments\":[],\"success_criteria\":[\"Evidence returned\"]}]}"
                }]
              }],
              "usage": {
                "input_tokens": 1300,
                "output_tokens": 80,
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}
              }
            }"""
        )
        val tool = R52ToolSpec(
            id = "r52.audit.read",
            description = "Read-only audit tool.",
            risk = R52ToolRisk.READ_ONLY,
            requiresHumanApproval = false,
            maxArgumentCount = 0
        )
        val tracker = R52ModelUsageTracker()
        val adapter = OpenAiResponsesReasoningAdapter(
            transport = R52ResponsesTransport { request ->
                captured = request
                response
            },
            model = "gpt-6.2-sol",
            availableTools = listOf(tool),
            usageTracker = tracker
        )

        val plan = adapter.interpret(
            "Audit current state",
            R52CognitiveState(workingMemory = listOf("dynamic-memory-entry"))
        )

        val request = captured ?: error("Request was not captured.")
        val input = request.getJSONArray("input")
        assertEquals(2, input.length())
        assertEquals("developer", input.getJSONObject(0).getString("role"))
        assertEquals("user", input.getJSONObject(1).getString("role"))
        val developerBlock = input.getJSONObject(0).getJSONArray("content").getJSONObject(0)
        assertEquals("input_text", developerBlock.getString("type"))
        assertEquals("explicit", developerBlock.getJSONObject("prompt_cache_breakpoint").getString("mode"))
        assertTrue(developerBlock.getString("text").contains("r52.audit.read"))
        assertTrue(developerBlock.getString("text").contains("r52-planner-v2"))
        assertEquals("explicit", request.getJSONObject("prompt_cache_options").getString("mode"))
        assertTrue(input.getJSONObject(1).getString("content").contains("Audit current state"))
        assertTrue(input.getJSONObject(1).getString("content").contains("dynamic-memory-entry"))
        assertFalse(request.has("instructions"))
        assertEquals("r52.audit.read", plan.steps.single().toolId)
        assertEquals(1, tracker.snapshot().calls)
    }

    @Test
    fun responseUsageIsRecordedBeforePlanParsingFails() {
        val tracker = R52ModelUsageTracker()
        val adapter = OpenAiResponsesReasoningAdapter(
            transport = R52ResponsesTransport {
                JSONObject(
                    """{
                      "status": "completed",
                      "output": [],
                      "usage": {
                        "input_tokens": 900,
                        "output_tokens": 10,
                        "input_tokens_details": {"cached_tokens": 128}
                      }
                    }"""
                )
            },
            model = "gpt-6.2-sol",
            availableTools = emptyList(),
            usageTracker = tracker
        )

        try {
            adapter.interpret("Trigger output parsing failure", R52CognitiveState())
            throw AssertionError("Expected malformed output to fail.")
        } catch (_: IllegalStateException) {
            // Expected: usage must already have been captured.
        }

        val snapshot = tracker.snapshot()
        assertEquals(1, snapshot.calls)
        assertEquals(1, snapshot.failedCalls)
        assertEquals(900, snapshot.inputTokens)
        assertEquals(128, snapshot.cachedInputTokens)
    }
}
