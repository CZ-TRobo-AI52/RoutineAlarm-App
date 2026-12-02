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
                R52PlanStep(
                    description = "Understand the task and identify success criteria.",
                    successCriteria = listOf("Task requirements are explicit.")
                ),
                R52PlanStep(
                    description = "Execute the smallest safe experiment.",
                    successCriteria = listOf("An observable outcome is produced.")
                ),
                R52PlanStep(
                    description = "Observe the outcome and revise the plan if necessary.",
                    successCriteria = listOf("Prediction error is recorded.")
                ),
                R52PlanStep(
                    description = "Verify the result against the success criteria.",
                    successCriteria = listOf("Result is independently verified.")
                )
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

    init {
        val recentEvents = memory.events(100)
        val cognitiveEvents = recentEvents.filter {
            it.type != R52EventType.MODEL_USAGE_RECORDED && it.type != R52EventType.MODEL_CALL_FAILED
        }.takeLast(20)
        val restoredLessons = memory.experiences(10).map { "LESSON: " + it.lesson }
        state = state.copy(
            workingMemory = (cognitiveEvents.map { it.type.name + ": " + it.summary } + restoredLessons).takeLast(20),
            world = R52WorldState(
                lastObservations = cognitiveEvents
                    .filter { it.type == R52EventType.OBSERVATION }
                    .map { it.summary }
                    .takeLast(20)
            )
        )
    }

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
        return createPlan(goal)
    }

    private fun createPlan(goal: R52Goal): R52Plan {
        val rawPlan = reasoning.interpret(goal.objective, state)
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

    fun replan(goalId: String, task: String = goals.get(goalId)?.objective ?: ""): R52Plan {
        val goal = goals.get(goalId) ?: error("Unknown goal: " + goalId)
        val rawPlan = reasoning.interpret(task, state)
        val plan = rawPlan.copy(
            goalId = goal.id,
            confidence = (rawPlan.confidence * 0.9).coerceIn(0.0, 1.0)
        )
        state = state.copy(activePlan = plan, self = state.self.copy(lastCycleAt = Instant.now()))
        memory.append(
            R52Event(
                type = R52EventType.PLAN_CREATED,
                summary = "Replanned after outcome for " + goal.objective,
                payload = mapOf("goalId" to goal.id, "stepCount" to plan.steps.size.toString())
            )
        )
        return plan
    }

    fun goal(goalId: String): R52Goal? = goals.get(goalId)

    fun completeGoal(goalId: String) {
        val goal = goals.get(goalId) ?: return
        goals.update(goal.copy(status = R52Goal.Status.COMPLETED, progress = 1.0))
        state = state.copy(
            self = state.self.copy(
                activeGoalIds = goals.active().map { it.id },
                lastCycleAt = Instant.now()
            )
        )
        memory.append(
            R52Event(
                type = R52EventType.OUTCOME_OBSERVED,
                summary = "Goal completed and independently verified.",
                payload = mapOf("goalId" to goalId)
            )
        )
    }

    fun blockGoal(goalId: String, reason: String) {
        val goal = goals.get(goalId) ?: return
        goals.update(goal.copy(status = R52Goal.Status.BLOCKED))
        memory.append(
            R52Event(
                type = R52EventType.ERROR_DETECTED,
                summary = "Goal blocked: " + reason,
                payload = mapOf("goalId" to goalId)
            )
        )
    }

    fun proposeAction(goalId: String, step: R52PlanStep) {
        memory.append(
            R52Event(
                type = R52EventType.ACTION_PROPOSED,
                summary = step.description,
                payload = mapOf("goalId" to goalId, "stepId" to step.id)
            )
        )
    }

    fun recordActionExecuted(goalId: String, step: R52PlanStep, result: R52ActionResult) {
        memory.append(
            R52Event(
                type = R52EventType.ACTION_EXECUTED,
                summary = result.actual,
                payload = mapOf(
                    "goalId" to goalId,
                    "stepId" to step.id,
                    "success" to result.success.toString(),
                    "evidence" to result.evidence.name
                )
            )
        )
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
    fun experiences(limit: Int = 100): List<R52Experience> = memory.experiences(limit)
    fun capabilities(): List<R52Capability> = capabilities.all()
}
