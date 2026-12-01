package com.cztr.routinealarm.r52

class R52ImprovementEngine {
    fun propose(gap: R52CapabilityGap): R52ImprovementProposal {
        val target = gap.requirement.capabilityId
        return R52ImprovementProposal(
            targetCapability = target,
            hypothesis = "Targeted practice and an isolated strategy change will improve " + target + ".",
            experiment = "Run a bounded benchmark on " + target + " before and after the strategy change.",
            expectedGain = gap.deficit.coerceAtMost(0.25),
            rollbackCondition = "Rollback if benchmark score decreases or any protected regression suite fails."
        )
    }
}
