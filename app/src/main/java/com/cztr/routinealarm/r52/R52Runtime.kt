package com.cztr.routinealarm.r52

import android.content.Context
import com.cztr.routinealarm.PersonalSchedule
import org.json.JSONObject
import java.security.MessageDigest
import java.time.Instant

data class R52RuntimeCycleReport(
    val goalId: String,
    val modelId: String,
    val promptVersion: String,
    val startedAt: Instant,
    val elapsedMs: Long,
    val completed: Boolean,
    val trials: Int,
    val passedTrials: Int,
    val successRate: Double,
    val repeatable: Boolean,
    val eventsBefore: Int,
    val eventsAfter: Int,
    val lessonsRecorded: Int,
    val modelCalls: Int,
    val inputTokens: Int,
    val outputTokens: Int,
    val cachedInputTokens: Int,
    val cacheWriteTokens: Int,
    val cacheWriteTokens30m: Int,
    val cacheWriteTokens12h: Int,
    val failedModelCalls: Int,
    val totalModelLatencyMs: Long,
    val usagePersistenceFailures: Int,
    val estimatedCostUsd: Double?,
    val verification: String
) {
    val cacheHitRate: Double
        get() = if (inputTokens == 0) 0.0 else cachedInputTokens.toDouble() / inputTokens.toDouble()
}

/** Real app composition root: persistent memory + remote reasoning + allowlisted local tools. */
class R52Runtime private constructor(
    private val core: R52CognitiveCore,
    private val loop: R52ClosedLoop,
    private val modelId: String,
    private val usageTracker: R52ModelUsageTracker
) {
    /** Runs the same non-destructive real-app benchmark repeatedly against the live local schedule. */
    fun runScheduleIntegrityAudit(trials: Int = 3): R52RuntimeCycleReport {
        require(trials in 1..5) { "Trial count must be between 1 and 5." }
        val start = Instant.now()
        val startedNanos = System.nanoTime()
        val before = core.events()
        val usageBefore = usageTracker.snapshot()
        val outcomes = mutableListOf<String>()
        var passed = 0
        var lastGoalId = ""
        repeat(trials) {
            val result = loop.run(
                "Audit the live RoutineAlarm schedule without exposing event titles or spoken text. " +
                    "Use the registered read-only schedule snapshot tool to obtain total event count, " +
                    "enabled count, unique ID count and SHA-256 digest of sorted event IDs. " +
                    "Do not modify schedules. Return a concise evidence-based audit. " +
                    "This is repeat trial " + (it + 1) + " of " + trials + "."
            )
            lastGoalId = result.goalId
            if (result.completed) passed += 1
            result.lastOutcome?.actual?.let { outcomes += it }
        }
        val after = core.events()
        val repeatable = outcomes.size == trials && outcomes.distinct().size == 1
        val usageAfter = usageTracker.snapshot()
        val successRate = passed.toDouble() / trials.toDouble()
        val completed = passed == trials && repeatable
        return R52RuntimeCycleReport(
            goalId = lastGoalId,
            modelId = modelId,
            promptVersion = OpenAiResponsesReasoningAdapter.PROMPT_VERSION,
            startedAt = start,
            elapsedMs = ((System.nanoTime() - startedNanos) / 1_000_000L).coerceAtLeast(0),
            completed = completed,
            trials = trials,
            passedTrials = passed,
            successRate = successRate,
            repeatable = repeatable,
            eventsBefore = before.size,
            eventsAfter = after.size,
            lessonsRecorded = after.count { it.type == R52EventType.LESSON_LEARNED } -
                before.count { it.type == R52EventType.LESSON_LEARNED },
            modelCalls = usageAfter.calls - usageBefore.calls,
            inputTokens = usageAfter.inputTokens - usageBefore.inputTokens,
            outputTokens = usageAfter.outputTokens - usageBefore.outputTokens,
            cachedInputTokens = usageAfter.cachedInputTokens - usageBefore.cachedInputTokens,
            cacheWriteTokens = usageAfter.cacheWriteTokens - usageBefore.cacheWriteTokens,
            cacheWriteTokens30m = usageAfter.cacheWriteTokens30m - usageBefore.cacheWriteTokens30m,
            cacheWriteTokens12h = usageAfter.cacheWriteTokens12h - usageBefore.cacheWriteTokens12h,
            failedModelCalls = usageAfter.failedCalls - usageBefore.failedCalls,
            totalModelLatencyMs = usageAfter.totalLatencyMs - usageBefore.totalLatencyMs,
            usagePersistenceFailures = usageAfter.persistenceFailures - usageBefore.persistenceFailures,
            estimatedCostUsd = if (usageBefore.estimatedCostUsd != null && usageAfter.estimatedCostUsd != null)
                usageAfter.estimatedCostUsd - usageBefore.estimatedCostUsd else null,
            verification = outcomes.firstOrNull() ?: "No tool outcome"
        )
    }

    companion object {
        fun create(context: Context): R52Runtime {
            val settings = R52RuntimeSettings(context)
            check(settings.isConfigured()) {
                "R52 model gateway is not configured. Set HTTPS gateway URL, model ID and device pairing code."
            }
            val credentialProvider = R52GatewaySessionCredentialProvider(
                gatewayBaseUrl = settings.gatewayBaseUrl,
                pairingCodeProvider = R52PairingCodeProvider { settings.readPairingCode() },
                deviceId = settings.deviceId
            )
            val spec = R52ToolSpec(
                id = "r52.schedule.integrity_snapshot",
                description = "Read-only aggregate audit of RoutineAlarm schedule integrity. Returns counts and a SHA-256 digest of event IDs; never returns titles or spoken text.",
                risk = R52ToolRisk.READ_ONLY,
                requiresHumanApproval = false,
                maxArgumentCount = 0
            )
            val tools = listOf(spec)
            val executor = R52SafeToolExecutor(
                specs = mapOf(spec.id to spec),
                handlers = mapOf(spec.id to R52ToolHandler { arguments ->
                    require(arguments.isEmpty()) { "This tool accepts no arguments." }
                    scheduleSnapshot(PersonalSchedule.allEvents)
                }),
                policy = R52ToolExecutionPolicy(
                    allowedToolIds = setOf(spec.id),
                    maxExecutionsPerRun = 3,
                    maxArgumentCharacters = 512
                )
            )
            val memory = AndroidR52Memory(context)
            val usageTracker = R52ModelUsageTracker(modelId = settings.modelId) { record ->
                val payload = mapOf(
                    "requestId" to record.requestId,
                    "modelId" to settings.modelId,
                    "promptVersion" to OpenAiResponsesReasoningAdapter.PROMPT_VERSION,
                    "outcome" to record.outcome,
                    "latencyMs" to record.latencyMs.toString(),
                    "inputTokens" to record.inputTokens.toString(),
                    "outputTokens" to record.outputTokens.toString(),
                    "cachedInputTokens" to record.cachedInputTokens.toString(),
                    "cacheWriteTokens" to record.cacheWriteTokens.toString(),
                    "cacheWriteTokens30m" to record.cacheWriteTokens30m.toString(),
                    "cacheWriteTokens12h" to record.cacheWriteTokens12h.toString(),
                    "estimatedCostUsd" to (record.estimatedCostUsd?.toString() ?: "unknown"),
                    "pricingVersion" to record.pricingVersion
                )
                memory.append(
                    R52Event(
                        timestamp = record.timestamp,
                        type = if (record.outcome == "RESPONSE_RECEIVED") R52EventType.MODEL_USAGE_RECORDED
                            else R52EventType.MODEL_CALL_FAILED,
                        summary = "R52 model request telemetry: " + record.outcome,
                        payload = payload
                    )
                )
            }
            val core = R52CognitiveCore(
                memory = memory,
                reasoning = OpenAiResponsesReasoningAdapter(
                    transport = R52GatewayResponsesTransport(settings.gatewayBaseUrl, credentialProvider),
                    model = settings.modelId,
                    availableTools = tools,
                    reasoningEffort = "medium",
                    usageTracker = usageTracker
                )
            )
            val verifier = R52OutcomeVerifier { _, outcome ->
                if (!outcome.success) false else {
                    runCatching {
                        val actual = JSONObject(outcome.actual)
                        val expected = JSONObject(scheduleSnapshot(PersonalSchedule.allEvents))
                        actual.optInt("total_events", -1) == expected.optInt("total_events", -2) &&
                            actual.optInt("enabled_events", -1) == expected.optInt("enabled_events", -2) &&
                            actual.optInt("unique_ids", -1) == expected.optInt("unique_ids", -2) &&
                            actual.optString("ids_sha256") == expected.optString("ids_sha256")
                    }.getOrDefault(false)
                }
            }
            return R52Runtime(core, R52ClosedLoop(core, executor, verifier, maxCycles = 3), settings.modelId, usageTracker)
        }

        private fun scheduleSnapshot(events: List<com.cztr.routinealarm.RoutineEvent>): String {
            val ids = events.map { it.id }.sorted()
            val digest = MessageDigest.getInstance("SHA-256")
                .digest(ids.joinToString("\n").toByteArray(Charsets.UTF_8))
                .joinToString("") { "%02x".format(it.toInt() and 0xff) }
            return JSONObject()
                .put("total_events", events.size)
                .put("enabled_events", events.count { it.enabled })
                .put("unique_ids", ids.toSet().size)
                .put("ids_sha256", digest)
                .toString()
        }
    }
}
