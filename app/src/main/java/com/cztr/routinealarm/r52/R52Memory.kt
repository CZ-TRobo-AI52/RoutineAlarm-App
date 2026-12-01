package com.cztr.routinealarm.r52

interface R52Memory {
    fun append(event: R52Event)
    fun events(limit: Int = 100): List<R52Event>
    fun remember(experience: R52Experience)
    fun experiences(limit: Int = 100): List<R52Experience>
}

class InMemoryR52Memory : R52Memory {
    private val eventLog = mutableListOf<R52Event>()
    private val experienceLog = mutableListOf<R52Experience>()

    override fun append(event: R52Event) {
        eventLog += event
    }

    override fun events(limit: Int): List<R52Event> =
        eventLog.takeLast(limit.coerceAtLeast(0))

    override fun remember(experience: R52Experience) {
        experienceLog += experience
    }

    override fun experiences(limit: Int): List<R52Experience> =
        experienceLog.takeLast(limit.coerceAtLeast(0))
}
