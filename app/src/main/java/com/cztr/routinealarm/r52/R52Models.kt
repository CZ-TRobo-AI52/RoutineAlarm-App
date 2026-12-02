package com.cztr.routinealarm.r52

import java.time.Instant
import java.util.UUID

enum class R52EventType {
    OBSERVATION, GOAL_CREATED, PLAN_CREATED, ACTION_PROPOSED, ACTION_EXECUTED,
    OUTCOME_OBSERVED, ERROR_DETECTED, LESSON_LEARNED, CAPABILITY_CHANGED,
    IMPROVEMENT_PROPOSED, BENCHMARK_COMPLETED, MODEL_USAGE_RECORDED, MODEL_CALL_FAILED
}

enum class R52EvidenceLevel { NONE, OBSERVED, TESTED, BENCHMARKED, VERIFIED }

data class R52Event(
    val id: String = UUID.randomUUID().toString(),
    val timestamp: Instant = Instant.now(),
    val type: R52EventType,
    val summary: String,
    val payload: Map<String, String> = emptyMap(),
    val causalParentId: String? = null,
    val confidence: Double = 0.0
)

data class R52Goal(
    val id: String = UUID.randomUUID().toString(),
    val objective: String,
    val reason: String = "",
    val priority: Int = 50,
    val successCriteria: List<String> = emptyList(),
    val failureCriteria: List<String> = emptyList(),
    val status: Status = Status.ACTIVE,
    val progress: Double = 0.0
) {
    enum class Status { ACTIVE, BLOCKED, COMPLETED, REJECTED }
}

data class R52Capability(
    val id: String,
    val name: String,
    val score: Double,
    val evidence: R52EvidenceLevel,
    val benchmarkCount: Int = 0,
    val lastError: String? = null
)

data class R52CapabilityRequirement(val capabilityId: String, val minimumScore: Double)
data class R52CapabilityGap(val requirement: R52CapabilityRequirement, val currentScore: Double, val deficit: Double)

data class R52PlanStep(
    val id: String = UUID.randomUUID().toString(),
    val description: String,
    val requiredCapabilities: List<R52CapabilityRequirement> = emptyList(),
    val successCriteria: List<String> = emptyList(),
    val toolId: String? = null,
    val arguments: Map<String, String> = emptyMap()
)

data class R52Plan(
    val goalId: String,
    val steps: List<R52PlanStep>,
    val rationale: String,
    val confidence: Double,
    val inputTokens: Int = 0,
    val outputTokens: Int = 0
)

data class R52Experience(
    val eventId: String,
    val goalId: String?,
    val expected: String,
    val actual: String,
    val error: Double,
    val lesson: String,
    val transferableTo: List<String> = emptyList()
)

data class R52SelfModel(
    val identity: String = "Robo-AI52",
    val activeGoalIds: List<String> = emptyList(),
    val capabilityIds: List<String> = emptyList(),
    val knownLimitations: List<String> = emptyList(),
    val uncertainty: Double = 1.0,
    val lastCycleAt: Instant? = null
)

data class R52WorldState(val facts: Map<String, String> = emptyMap(), val lastObservations: List<String> = emptyList())
data class R52CognitiveState(
    val self: R52SelfModel = R52SelfModel(),
    val world: R52WorldState = R52WorldState(),
    val workingMemory: List<String> = emptyList(),
    val activePlan: R52Plan? = null
)
data class R52ImprovementProposal(
    val targetCapability: String,
    val hypothesis: String,
    val experiment: String,
    val expectedGain: Double,
    val rollbackCondition: String
)
data class R52BenchmarkResult(
    val capabilityId: String,
    val score: Double,
    val evidence: R52EvidenceLevel,
    val passed: Boolean,
    val details: String
)
