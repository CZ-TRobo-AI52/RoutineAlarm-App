package com.cztr.routinealarm.r52

import android.content.Context
import android.os.Looper
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant

class AndroidR52Memory(
    context: Context,
    private val preferencesName: String = "r52_cognitive_memory_v1"
) : R52Memory {
    private val usageLock = Any()
    private val preferences = context.applicationContext.getSharedPreferences(
        preferencesName,
        Context.MODE_PRIVATE
    )

    override fun append(event: R52Event) {
        val events = readArray("events")
        events.put(
            JSONObject()
                .put("id", event.id)
                .put("timestamp", event.timestamp.toString())
                .put("type", event.type.name)
                .put("summary", event.summary)
                .put("payload", JSONObject(event.payload))
                .put("causalParentId", event.causalParentId)
                .put("confidence", event.confidence)
        )
        writeArray("events", events)
    }

    override fun events(limit: Int): List<R52Event> =
        readArray("events").toEventList().takeLast(limit.coerceAtLeast(0))

    override fun remember(experience: R52Experience) {
        val experiences = readArray("experiences")
        experiences.put(
            JSONObject()
                .put("eventId", experience.eventId)
                .put("goalId", experience.goalId)
                .put("expected", experience.expected)
                .put("actual", experience.actual)
                .put("error", experience.error)
                .put("lesson", experience.lesson)
                .put("transferableTo", JSONArray(experience.transferableTo))
        )
        writeArray("experiences", experiences)
    }

    override fun experiences(limit: Int): List<R52Experience> =
        readArray("experiences").toExperienceList().takeLast(limit.coerceAtLeast(0))

    override fun appendModelUsage(record: R52ModelUsageRecord) = synchronized(usageLock) {
        val records = readArray("model_usage_records")
        records.put(
            JSONObject()
                .put("requestId", record.requestId)
                .put("timestamp", record.timestamp.toString())
                .put("outcome", record.outcome)
                .put("latencyMs", record.latencyMs)
                .put("inputTokens", record.inputTokens)
                .put("outputTokens", record.outputTokens)
                .put("cachedInputTokens", record.cachedInputTokens)
                .put("cacheWriteTokens", record.cacheWriteTokens)
                .put("cacheWriteTokens30m", record.cacheWriteTokens30m)
                .put("cacheWriteTokens12h", record.cacheWriteTokens12h)
                .put("estimatedCostUsd", record.estimatedCostUsd ?: JSONObject.NULL)
                .put("pricingVersion", record.pricingVersion)
        )
        val retained = JSONArray()
        val first = (records.length() - MAX_MODEL_USAGE_RECORDS).coerceAtLeast(0)
        for (index in first until records.length()) retained.put(records.getJSONObject(index))
        check(writeArrayBlocking("model_usage_records", retained)) { "Model usage persistence failed." }
    }

    override fun modelUsageRecords(limit: Int): List<R52ModelUsageRecord> = synchronized(usageLock) {
        readArray("model_usage_records").toModelUsageList().takeLast(limit.coerceAtLeast(0))
    }

    fun clear() {
        preferences.edit().clear().apply()
    }

    private companion object { const val MAX_MODEL_USAGE_RECORDS = 500 }

    private fun readArray(key: String): JSONArray =
        runCatching { JSONArray(preferences.getString(key, "[]") ?: "[]") }
            .getOrElse { JSONArray() }

    private fun writeArray(key: String, value: JSONArray) {
        preferences.edit().putString(key, value.toString()).apply()
    }

    /** Model usage is telemetry for billing/reproducibility; confirm the disk write before returning. */
    private fun writeArrayBlocking(key: String, value: JSONArray): Boolean {
        val editor = preferences.edit().putString(key, value.toString())
        // Never block Android's main thread on disk I/O. Model requests normally run on workers;
        // the apply path keeps tests and accidental main-thread callers responsive.
        return if (Looper.myLooper() == Looper.getMainLooper()) {
            editor.apply()
            true
        } else {
            editor.commit()
        }
    }

    private fun JSONArray.toEventList(): List<R52Event> =
        (0 until length()).mapNotNull { index ->
            runCatching {
                val json = getJSONObject(index)
                val payloadJson = json.optJSONObject("payload") ?: JSONObject()
                val payload = payloadJson.keys().asSequence().associateWith { payloadJson.getString(it) }
                R52Event(
                    id = json.getString("id"),
                    timestamp = Instant.parse(json.getString("timestamp")),
                    type = R52EventType.valueOf(json.getString("type")),
                    summary = json.getString("summary"),
                    payload = payload,
                    causalParentId = json.optString("causalParentId").ifBlank { null },
                    confidence = json.optDouble("confidence", 0.0)
                )
            }.getOrNull()
        }

    private fun JSONArray.toModelUsageList(): List<R52ModelUsageRecord> =
        (0 until length()).mapNotNull { index ->
            runCatching {
                val json = getJSONObject(index)
                R52ModelUsageRecord(
                    requestId = json.getString("requestId"),
                    timestamp = Instant.parse(json.getString("timestamp")),
                    outcome = json.getString("outcome"),
                    latencyMs = json.getLong("latencyMs"),
                    inputTokens = json.optInt("inputTokens", 0),
                    outputTokens = json.optInt("outputTokens", 0),
                    cachedInputTokens = json.optInt("cachedInputTokens", 0),
                    cacheWriteTokens = json.optInt("cacheWriteTokens", 0),
                    cacheWriteTokens30m = json.optInt("cacheWriteTokens30m", 0),
                    cacheWriteTokens12h = json.optInt("cacheWriteTokens12h", 0),
                    estimatedCostUsd = if (json.isNull("estimatedCostUsd")) null else json.optDouble("estimatedCostUsd"),
                    pricingVersion = json.optString("pricingVersion", "unknown")
                )
            }.getOrNull()
        }

    private fun JSONArray.toExperienceList(): List<R52Experience> =
        (0 until length()).mapNotNull { index ->
            runCatching {
                val json = getJSONObject(index)
                val transferable = json.optJSONArray("transferableTo")
                    ?.let { array -> (0 until array.length()).map { i -> array.getString(i) } }
                    ?: emptyList()
                R52Experience(
                    eventId = json.getString("eventId"),
                    goalId = json.optString("goalId").ifBlank { null },
                    expected = json.getString("expected"),
                    actual = json.getString("actual"),
                    error = json.getDouble("error"),
                    lesson = json.getString("lesson"),
                    transferableTo = transferable
                )
            }.getOrNull()
        }
}
