package com.cztr.routinealarm.r52

enum class R52AgentRole {
    EXPLORER, PLANNER, BUILDER, CRITIC, VERIFIER, RED_TEAM
}

data class R52AgentOpinion(
    val role: R52AgentRole,
    val proposal: String,
    val confidence: Double,
    val evidence: List<String> = emptyList()
)

data class R52ConflictDecision(
    val selected: R52AgentOpinion?,
    val rejected: List<R52AgentOpinion>,
    val reason: String
)

class R52ConflictResolver {
    fun resolve(opinions: List<R52AgentOpinion>): R52ConflictDecision {
        if (opinions.isEmpty()) return R52ConflictDecision(null, emptyList(), "No opinions")
        val ranked = opinions.sortedWith(
            compareByDescending<R52AgentOpinion> { it.evidence.isNotEmpty() }
                .thenByDescending { it.confidence }
        )
        val selected = ranked.first()
        return R52ConflictDecision(
            selected = selected,
            rejected = ranked.drop(1),
            reason = "Evidence-first selection; confidence breaks ties."
        )
    }
}
