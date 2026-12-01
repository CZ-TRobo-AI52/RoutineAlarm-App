package com.cztr.routinealarm.r52

import java.time.Instant

interface R52ReasoningAdapter {
    fun interpret(task: String, state: R52CognitiveState): R52Plan
}

class HeuristicR52ReasoningAdapter : R52ReasoningAdapter {
    override fun interpret(task: String, state: R52CognitiveState): R52Plan {
        return R52Plan(
            goalId = "pending",
            steps = listOf(
                R52PlanStep(description = "Understand the task and identify success criteria."),
                R52PlanStep(description = "Execute the smallest safe experiment."),
                R52PlanStep(description = "Observe the outcome and revise the plan if necessary."),
                R52PlanStep(description = "Verify the result against the success criteria.")
            ),
            rationale = "Generic fallback plan; a model-backed adapter can replace it.",
            confidence = 0.35
        )
    }
}

class R52CognitiveCore(
    private val memory: R52Memory = InMemoryR52Memory(),
    private val capabilities: R52CapabilityRegistry = R52CapabilityRegistry(),
    private val goals: R52GoalManager = R52GoalManager(),
    private val reasoning: R52ReasoningAdapter = HeuristicR52ReasoningAdapter(),
    private val learning: R52LearningEngine = R52LearningEngine(memory),
    private val improvement: R52ImprovementEngine = R52ImprovementEngine()
) {
    private var state = R52CognitiveState()

    fun observe(observation: String, facts: Map<String, String> = emptyMap()) {
        state = state.copy(
            world = R52WorldState(
                facts = state.world.facts + facts,
                lastObservations = (state.world.lastObservations + observation).takeLast(20)
            ),
            workingMemory = (state.workingMemory + observation).takeLast(20)
        )
        memory.append(
            R52Event(
                type = R52EventType.OBSERVATION,
                summary = observation,
                payload = facts
            )
        )
    }

    fun acceptTask(task: String, priority: Int = 50): R52Plan {
        val goal = goals.add(
            R52Goal(
                objective = task,
                priority = priority,
                successCriteria = listOf("Task completed and result independently verified.")
            )
        )
        val rawPlan = reasoning.interpret(task, state)
        val plan = rawPlan.copy(goalId = goal.id)
        state = state.copy(
            self = state.self.copy(
                activeGoalIds = goals.active().map { it.id },
                lastCycleAt = Instant.now()
            ),
            activePlan = plan
        )
        memory.append(
            R52Event(
                type = R52EventType.GOAL_CREATED,
                summary = goal.objective,
                payload = mapOf("goalId" to goal.id)
            )
        )
        memory.append(
            R52Event(
                type = R52EventType.PLAN_CREATED,
                summary = "Plan created for " + goal.objective,
                payload = mapOf("goalId" to goal.id, "stepCount" to plan.steps.size.toString())
            )
        )
        return plan
    }

    fun recordOutcome(
        goalId: String,
        expected: String,
        actual: String,
        error: Double,
        lesson: String,
        transferableCapabilities: List<String> = emptyList()
    ) {
        val experience = R52Experience(
            eventId = java.util.UUID.randomUUID().toString(),
            goalId = goalId,
            expected = expected,
            actual = actual,
            error = error.coerceIn(0.0, 1.0),
            lesson = lesson,
            transferableTo = transferableCapabilities
        )
        val lessonEvent = learning.learn(experience)
        memory.append(lessonEvent.copy(causalParentId = experience.eventId))
        if (experience.error > 0.0) {
            memory.append(
                R52Event(
                    type = R52EventType.ERROR_DETECTED,
                    summary = "Prediction error detected for goal " + goalId,
                    payload = mapOf("error" to experience.error.toString()),
                    causalParentId = experience.eventId
                )
            )
        }
    }

    fun identifyGaps(requirements: List<R52CapabilityRequirement>): List<R52CapabilityGap> =
        capabilities.gaps(requirements)

    fun proposeImprovement(requirement: R52CapabilityRequirement): R52ImprovementProposal? {
        val gap = capabilities.gaps(listOf(requirement)).firstOrNull() ?: return null
        val proposal = improvement.propose(gap)
        memory.append(
            R52Event(
                type = R52EventType.IMPROVEMENT_PROPOSED,
                summary = proposal.hypothesis,
                payload = mapOf("capability" to proposal.targetCapability)
            )
        )
        return proposal
    }

    fun applyBenchmark(result: R52BenchmarkResult) {
        capabilities.applyBenchmark(result)
        memory.append(
            R52Event(
                type = R52EventType.BENCHMARK_COMPLETED,
                summary = if (result.passed) {
                    "Benchmark passed for " + result.capabilityId
                } else {
                    "Benchmark failed for " + result.capabilityId
                },
                payload = mapOf(
                    "score" to result.score.toString(),
                    "evidence" to result.evidence.name
                )
            )
        )
    }

    fun snapshot(): R52CognitiveState = state
    fun events(limit: Int = 100): List<R52Event> = memory.events(limit)
    fun capabilities(): List<R52Capability> = capabilities.all()
}
