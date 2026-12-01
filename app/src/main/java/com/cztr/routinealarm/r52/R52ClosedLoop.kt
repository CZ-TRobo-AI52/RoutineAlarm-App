package com.cztr.routinealarm.r52

data class R52ActionResult(
    val success: Boolean,
    val actual: String,
    val error: Double,
    val evidence: R52EvidenceLevel = if (success) R52EvidenceLevel.TESTED else R52EvidenceLevel.OBSERVED,
    val details: String = ""
)

fun interface R52ActionExecutor {
    fun execute(step: R52PlanStep): R52ActionResult
}

fun interface R52OutcomeVerifier {
    fun verify(goal: R52Goal, result: R52ActionResult): Boolean
}

data class R52ClosedLoopResult(
    val goalId: String,
    val completed: Boolean,
    val cycles: Int,
    val finalPlan: R52Plan?,
    val lastOutcome: R52ActionResult?,
    val blockedReason: String? = null
)

class R52ClosedLoop(
    private val core: R52CognitiveCore,
    private val executor: R52ActionExecutor,
    private val verifier: R52OutcomeVerifier = R52OutcomeVerifier { _, result -> result.success },
    private val maxCycles: Int = 3
) {
    init {
        require(maxCycles in 1..20)
    }

    fun run(task: String, priority: Int = 50): R52ClosedLoopResult {
        var plan = core.acceptTask(task, priority)
        var lastOutcome: R52ActionResult? = null

        repeat(maxCycles) { cycle ->
            val step = plan.steps.firstOrNull()
                ?: return R52ClosedLoopResult(plan.goalId, true, cycle, plan, lastOutcome)

            core.proposeAction(plan.goalId, step)
            val outcome = executor.execute(step)
            core.recordActionExecuted(plan.goalId, step, outcome)
            lastOutcome = outcome
            core.observe(outcome.actual)

            val verified = core.goal(plan.goalId)?.let { goal ->
                verifier.verify(goal, outcome)
            } ?: false

            core.recordOutcome(
                goalId = plan.goalId,
                expected = step.successCriteria.joinToString("; ").ifBlank { step.description },
                actual = outcome.actual,
                error = if (verified) 0.0 else outcome.error.coerceIn(0.0, 1.0),
                lesson = if (verified) {
                    "Step verified: " + step.description
                } else {
                    "Step failed or was not verified: " + step.description + ". " + outcome.details
                }
            )

            if (verified) {
                core.completeGoal(plan.goalId)
                return R52ClosedLoopResult(plan.goalId, true, cycle + 1, plan, outcome)
            }

            val remaining = plan.steps.drop(1)
            plan = if (remaining.isNotEmpty()) {
                plan.copy(
                    steps = remaining,
                    confidence = (plan.confidence * 0.9).coerceAtLeast(0.0)
                )
            } else {
                core.replan(plan.goalId, task)
            }
        }

        core.blockGoal(
            plan.goalId,
            "Maximum closed-loop cycles reached without independent verification."
        )
        return R52ClosedLoopResult(
            goalId = plan.goalId,
            completed = false,
            cycles = maxCycles,
            finalPlan = plan,
            lastOutcome = lastOutcome,
            blockedReason = "Maximum closed-loop cycles reached without independent verification."
        )
    }
}
