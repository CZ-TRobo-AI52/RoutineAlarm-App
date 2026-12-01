package com.cztr.routinealarm.r52

data class R52ExperimentBudget(
    val maxDurationMs: Long = 30000,
    val maxTrials: Int = 3,
    val maxMemoryBytes: Long = 64L * 1024L * 1024L
) {
    init {
        require(maxDurationMs in 1000..300000)
        require(maxTrials in 1..20)
        require(maxMemoryBytes in 1024L..(1024L * 1024L * 1024L))
    }
}

data class R52ExperimentMeasurement(
    val score: Double,
    val regressions: Int,
    val durationMs: Long,
    val memoryBytes: Long,
    val evidence: R52EvidenceLevel,
    val details: String
)

interface R52ExperimentSandbox {
    fun measureBaseline(budget: R52ExperimentBudget): R52ExperimentMeasurement
    fun runCandidate(proposal: R52ImprovementProposal, budget: R52ExperimentBudget): R52ExperimentMeasurement
    fun rollbackCandidate()
}

data class R52ExperimentDecision(
    val accepted: Boolean,
    val baseline: R52ExperimentMeasurement,
    val candidate: R52ExperimentMeasurement,
    val reason: String
)

/** Candidate is accepted only when measured improvement is real and all resource/regression gates pass. */
class R52ExperimentRunner(
    private val sandbox: R52ExperimentSandbox,
    private val minimumGain: Double = 0.01
) {
    init { require(minimumGain in 0.0..1.0) }

    fun evaluate(
        proposal: R52ImprovementProposal,
        budget: R52ExperimentBudget = R52ExperimentBudget()
    ): R52ExperimentDecision {
        val baseline = sandbox.measureBaseline(budget)
        val candidate = try {
            sandbox.runCandidate(proposal, budget)
        } catch (failure: Exception) {
            sandbox.rollbackCandidate()
            throw failure
        }
        val withinBudget = candidate.durationMs in 0..budget.maxDurationMs &&
            candidate.memoryBytes in 0..budget.maxMemoryBytes
        val accepted = candidate.score >= baseline.score + minimumGain &&
            candidate.regressions == 0 &&
            candidate.evidence >= R52EvidenceLevel.BENCHMARKED &&
            withinBudget
        if (!accepted) sandbox.rollbackCandidate()
        val reason = when {
            !withinBudget -> "Candidate exceeded experiment resource budget."
            candidate.regressions > 0 -> "Candidate introduced protected regressions."
            candidate.evidence < R52EvidenceLevel.BENCHMARKED -> "Insufficient evidence level."
            candidate.score < baseline.score + minimumGain -> "Improvement threshold not reached."
            else -> "Candidate passed benchmark and resource gates."
        }
        return R52ExperimentDecision(accepted, baseline, candidate, reason)
    }
}
