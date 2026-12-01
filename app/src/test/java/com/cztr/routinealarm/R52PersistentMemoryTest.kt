package com.cztr.routinealarm

import android.content.Context
import com.cztr.routinealarm.r52.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment

@RunWith(RobolectricTestRunner::class)
class R52PersistentMemoryTest {
    @Test
    fun eventsAndExperiencesSurviveNewMemoryInstance() {
        val context: Context = RuntimeEnvironment.getApplication()
        val name = "r52_test_" + System.nanoTime()
        val first = AndroidR52Memory(context, name)

        first.append(
            R52Event(
                type = R52EventType.LESSON_LEARNED,
                summary = "persistent lesson",
                payload = mapOf("source" to "test")
            )
        )
        first.remember(
            R52Experience(
                eventId = "e1",
                goalId = "g1",
                expected = "success",
                actual = "partial",
                error = 0.5,
                lesson = "verify"
            )
        )

        val second = AndroidR52Memory(context, name)
        assertEquals("persistent lesson", second.events().single().summary)
        assertEquals("verify", second.experiences().single().lesson)
        second.clear()
    }
}
