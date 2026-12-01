package com.cztr.routinealarm.r52

class R52CapabilityRegistry {
    private val capabilities = linkedMapOf<String, R52Capability>()

    fun upsert(capability: R52Capability) {
        require(capability.score in 0.0..1.0)
        capabilities[capability.id] = capability
    }

    fun get(id: String): R52Capability? = capabilities[id]

    fun all(): List<R52Capability> = capabilities.values.toList()

    fun gaps(requirements: List<R52CapabilityRequirement>): List<R52CapabilityGap> =
        requirements.mapNotNull { requirement ->
            val current = capabilities[requirement.capabilityId]?.score ?: 0.0
            val deficit = requirement.minimumScore - current
            if (deficit > 0.0) R52CapabilityGap(requirement, current, deficit) else null
        }.sortedByDescending { it.deficit }

    fun applyBenchmark(result: R52BenchmarkResult) {
        val previous = capabilities[result.capabilityId]
        val score = result.score.coerceIn(0.0, 1.0)
        capabilities[result.capabilityId] = R52Capability(
            id = result.capabilityId,
            name = previous?.name ?: result.capabilityId,
            score = score,
            evidence = result.evidence,
            benchmarkCount = (previous?.benchmarkCount ?: 0) + 1,
            lastError = if (result.passed) null else result.details
        )
    }
}
