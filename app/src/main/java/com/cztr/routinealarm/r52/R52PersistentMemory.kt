package com.cztr.routinealarm.r52

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant

class AndroidR52Memory(
    context: Context,
    private val preferencesName: String = "r52_cognitive_memory_v1"
) : R52Memory {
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

    fun clear() {
        preferences.edit().clear().apply()
    }

    private fun readArray(key: String): JSONArray =
        runCatching { JSONArray(preferences.getString(key, "[]") ?: "[]") }
            .getOrElse { JSONArray() }

    private fun writeArray(key: String, value: JSONArray) {
        preferences.edit().putString(key, value.toString()).apply()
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
