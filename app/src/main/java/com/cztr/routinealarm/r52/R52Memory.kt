package com.cztr.routinealarm.r52

interface R52Memory {
    fun append(event: R52Event)
    fun events(limit: Int = 100): List<R52Event>
    fun remember(experience: R52Experience)
    fun experiences(limit: Int = 100): List<R52Experience>
    fun appendModelUsage(record: R52ModelUsageRecord)
    fun modelUsageRecords(limit: Int = 100): List<R52ModelUsageRecord>
}

class InMemoryR52Memory : R52Memory {
    private val eventLog = mutableListOf<R52Event>()
    private val experienceLog = mutableListOf<R52Experience>()
    private val modelUsageLog = mutableListOf<R52ModelUsageRecord>()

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

    override fun appendModelUsage(record: R52ModelUsageRecord) {
        modelUsageLog += record
        if (modelUsageLog.size > 500) modelUsageLog.removeAt(0)
    }

    override fun modelUsageRecords(limit: Int): List<R52ModelUsageRecord> =
        modelUsageLog.takeLast(limit.coerceAtLeast(0))
}
