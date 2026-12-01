package com.cztr.routinealarm.r52

class R52LearningEngine(private val memory: R52Memory) {
    fun learn(experience: R52Experience): R52Event {
        memory.remember(experience)
        return R52Event(
            type = R52EventType.LESSON_LEARNED,
            summary = experience.lesson,
            payload = mapOf(
                "error" to experience.error.toString(),
                "goalId" to (experience.goalId ?: ""),
                "transferCount" to experience.transferableTo.size.toString()
            )
        )
    }

    fun transferableLessons(capabilityId: String): List<R52Experience> =
        memory.experiences().filter { capabilityId in it.transferableTo }
}
