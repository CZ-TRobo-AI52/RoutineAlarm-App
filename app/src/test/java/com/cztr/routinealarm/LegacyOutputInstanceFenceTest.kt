@file:Suppress("DEPRECATION")
package com.cztr.routinealarm

import android.app.AlarmManager
import android.app.NotificationManager
import android.service.notification.StatusBarNotification
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.LooperMode
import org.robolectric.android.controller.ServiceController
import org.robolectric.shadow.api.Shadow
import org.robolectric.shadows.ShadowAlarmManager
import org.robolectric.shadows.ShadowTextToSpeech
import org.robolectric.util.ReflectionHelpers
import java.time.Duration
import java.util.Locale

/** Local instance addressing, no physical audio or durable CloseAck claim. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [28,31], shadows = [Alpha13ServiceAuthorityContractTest.ObservedSpeech::class])
@LooperMode(LooperMode.Mode.PAUSED)
class LegacyOutputInstanceFenceTest {
    private val context get() = RuntimeEnvironment.getApplication()
    private val notifications get() = context.getSystemService(NotificationManager::class.java)
    private lateinit var controller: ServiceController<AlarmService>
    private val service get() = controller.get()
    @Before fun setup() {
        assertTrue(context.getSharedPreferences("routinealarm_schedule",Context.MODE_PRIVATE).edit().clear().commit())
        ShadowAlarmManager.setCanScheduleExactAlarms(true)
        ShadowTextToSpeech.addLanguageAvailability(Locale.GERMAN)
        controller = Robolectric.buildService(AlarmService::class.java).create()
    }
    @After fun cleanup() {
        controller.destroy()
        val alarms=context.getSystemService(AlarmManager::class.java)
        shadowOf(alarms).scheduledAlarms.toList().forEach { it.operation?.let { p -> alarms.cancel(p);p.cancel() } }
    }
    private fun delivery(name:String) = Intent(context,AlarmService::class.java)
        .setData(Uri.parse("routinealarm://snooze/$name"))
        .putExtra(AlarmScheduler.EXTRA_TITLE,name)
        .putExtra(AlarmScheduler.EXTRA_SPOKEN_TEXT,name)
        .putExtra(AlarmScheduler.EXTRA_MODE,EventMode.ROUTINE.name)
        .putExtra(AlarmScheduler.EXTRA_RECURRING,false)
        .putExtra(AlarmScheduler.EXTRA_RESTORE_GENERATION,ScheduleState.restoreGeneration(context))
    private fun activityIntent():Intent = Intent(shadowOf(shadowOf(notifications)
        .getNotification(AlarmService.NOTIFICATION_ID).fullScreenIntent).savedIntent)
    private fun buttons(v:View):List<Button> = when(v) {
        is Button -> listOf(v)
        is ViewGroup -> (0 until v.childCount).flatMap { buttons(v.getChildAt(it)) }
        else -> emptyList()
    }
    private fun clickAndDeliver(intent:Intent,label:String) {
        val screen=Robolectric.buildActivity(AlarmActivity::class.java,intent).setup()
        buttons(screen.get().window.decorView).single { it.text==label }.performClick()
        val stop=requireNotNull(shadowOf(context).nextStartedService)
        assertEquals(AlarmService.ACTION_STOP,stop.action)
        service.onStartCommand(stop,0,3)
        screen.pause().stop().destroy()
    }
    private fun speech():Alpha13ServiceAuthorityContractTest.ObservedSpeech =
        Shadow.extract(ReflectionHelpers.getField<TextToSpeech>(service,"tts"))
    private fun replacementSurvives(label:String,sameIdentity:Boolean=false) {
        val first=delivery("A")
        service.onStartCommand(first,0,1)
        val old=activityIntent()
        val second=if(sameIdentity) Intent(first) else delivery("B")
        service.onStartCommand(second,0,2)
        service.onInit(TextToSpeech.SUCCESS)
        val observed=speech();observed.spoken.clear()
        clickAndDeliver(old,label)
        assertFalse("Old screen must not stop replacement",shadowOf(service).isStoppedBySelf)
        assertNotNull(shadowOf(notifications).getNotification(AlarmService.NOTIFICATION_ID))
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(8))
        assertTrue("Replacement still produces its repeat",observed.spoken.contains(if(sameIdentity) "A" else "B"))
    }
    @Test fun oldDoneCannotStopReplacement() = replacementSurvives("Erledigt")
    @Test fun oldSkipCannotStopReplacement() = replacementSurvives("Überspringen")
    @Test fun oldSnoozeCannotStopReplacement() {
        replacementSurvives("5 Minuten später")
        assertEquals(1,shadowOf(context.getSystemService(AlarmManager::class.java)).scheduledAlarms.size)
    }
    @Test fun sameDeliveryAndGenerationStillRequireNewOutputIdentity() = replacementSurvives("Erledigt",true)
    @Test fun currentScreenCanStopOwnPendingOutput() {
        service.onStartCommand(delivery("Current"),0,1)
        clickAndDeliver(activityIntent(),"Erledigt")
        service.onInit(TextToSpeech.SUCCESS)
        assertTrue(shadowOf(service).isStoppedBySelf)
        assertTrue(speech().spoken.isEmpty())
    }
    @Test fun unboundStopCannotStopActiveOutput() {
        service.onStartCommand(delivery("Current"),0,1)
        service.onStartCommand(Intent(context,AlarmService::class.java).setAction(AlarmService.ACTION_STOP),0,2)
        assertFalse(shadowOf(service).isStoppedBySelf)
        assertNotNull(shadowOf(notifications).getNotification(AlarmService.NOTIFICATION_ID))
    }
    @Test fun priorServiceInstanceCannotCloseRestartedService() {
        service.onStartCommand(delivery("Same"),0,1);val old=activityIntent()
        controller.destroy();controller=Robolectric.buildService(AlarmService::class.java).create()
        service.onStartCommand(delivery("Same"),0,2)
        clickAndDeliver(old,"Erledigt")
        assertFalse(shadowOf(service).isStoppedBySelf)
    }
    private fun fallbackPosts(): List<StatusBarNotification> =
        notifications.activeNotifications.filter { it.tag?.startsWith("alarm-fallback:") == true }

    private fun fallbackScreen(post: StatusBarNotification): Intent =
        Intent(shadowOf(requireNotNull(post.notification.contentIntent)).savedIntent)

    private fun clickFallback(intent: Intent, label: String) {
        val screen = Robolectric.buildActivity(AlarmActivity::class.java, intent).setup()
        val actions = buttons(screen.get().window.decorView)
        assertFalse("Fallback must not expose service-only output close", actions.any { it.text == "Nur Ausgabe schließen" })
        actions.single { it.text == label }.performClick()
        assertNull("Fallback action must not start AlarmService", shadowOf(context).nextStartedService)
        screen.pause().stop().destroy()
    }

    @Test @Config(sdk = [31])
    fun identicalFallbackDeliveryCreatesFreshOwnedOutputs() {
        service.onStartCommand(delivery("Live service"), 0, 1)
        val source = delivery("Same fallback")
        ShadowAlarmManager.setCanScheduleExactAlarms(false)
        AlarmReceiver().onReceive(context, source)
        val old = fallbackPosts().single()
        AlarmReceiver().onReceive(context, Intent(source))
        val newer = fallbackPosts().single { it.tag != old.tag }
        assertEquals(2, fallbackPosts().size)
        assertNotEquals(old.notification.contentIntent, newer.notification.contentIntent)
        assertNotEquals(fallbackScreen(old).data, fallbackScreen(newer).data)
        assertNotEquals(AlarmReceiver.fallbackToken(fallbackScreen(old)),
            AlarmReceiver.fallbackToken(fallbackScreen(newer)))

        clickFallback(fallbackScreen(old), "Nur Anzeige schließen")
        assertEquals(setOf(old.tag, newer.tag), fallbackPosts().map { it.tag }.toSet())
        clickFallback(fallbackScreen(old), "Erledigt")
        assertEquals(newer.tag, fallbackPosts().single().tag)
        clickFallback(fallbackScreen(old), "Überspringen") // Replayed old handle.
        assertEquals(newer.tag, fallbackPosts().single().tag)
        clickFallback(fallbackScreen(newer), "5 Minuten später")
        assertTrue(fallbackPosts().isEmpty())
        assertEquals(1, shadowOf(context.getSystemService(AlarmManager::class.java)).scheduledAlarms.size)
        assertNotNull(shadowOf(notifications).getNotification(AlarmService.NOTIFICATION_ID))
        assertFalse(shadowOf(service).isStoppedBySelf)
    }

    @Test @Config(sdk = [31])
    fun fallbackDoneAndSkipAreOwnedAndMalformedHandleCannotStopService() {
        ShadowAlarmManager.setCanScheduleExactAlarms(false)
        AlarmReceiver().onReceive(context, delivery("First"))
        val first = fallbackPosts().single()
        AlarmReceiver().onReceive(context, delivery("Second"))
        val second = fallbackPosts().single { it.tag != first.tag }
        val malformed = fallbackScreen(first).putExtra(AlarmReceiver.EXTRA_FALLBACK_OUTPUT,
            requireNotNull(AlarmReceiver.fallbackToken(fallbackScreen(second))))
        clickFallback(malformed, "Erledigt")
        assertEquals(2, fallbackPosts().size)
        clickFallback(fallbackScreen(first), "Erledigt")
        assertEquals(second.tag, fallbackPosts().single().tag)
        clickFallback(fallbackScreen(second), "Überspringen")
        assertTrue(fallbackPosts().isEmpty())
    }

    @Test @Config(sdk = [31], shadows = [
        Alpha13ServiceAuthorityContractTest.ObservedSpeech::class,
        LegacySnoozeRequestContractTest.ThrowsAfterRegistration::class,
    ])
    fun unknownSnoozeEffectRetainsOwnedFallbackUntilSuccessfulRetry() {
        ShadowAlarmManager.setCanScheduleExactAlarms(false)
        AlarmReceiver().onReceive(context, delivery("Uncertain"))
        val post = fallbackPosts().single()
        ShadowAlarmManager.setCanScheduleExactAlarms(true)
        val screen = Robolectric.buildActivity(AlarmActivity::class.java, fallbackScreen(post)).setup()
        buttons(screen.get().window.decorView).single { it.text == "5 Minuten später" }.performClick()
        assertFalse(screen.get().isFinishing)
        assertEquals(post.tag, fallbackPosts().single().tag)
        assertNull(shadowOf(context).nextStartedService)
        buttons(screen.get().window.decorView).single { it.text == "5 Min. erneut" }.performClick()
        assertTrue(screen.get().isFinishing)
        assertTrue(fallbackPosts().isEmpty())
        assertNull(shadowOf(context).nextStartedService)
        screen.pause().stop().destroy()
    }

    @Test fun oldNotificationHandleCannotAcquireNewInstanceAuthority() {
        service.onStartCommand(delivery("Same"),0,1)
        val old=shadowOf(notifications).getNotification(AlarmService.NOTIFICATION_ID).fullScreenIntent
        service.onStartCommand(delivery("Same"),0,2)
        val newer=shadowOf(notifications).getNotification(AlarmService.NOTIFICATION_ID).fullScreenIntent
        assertNotEquals("Different output instances need separate screen PendingIntents",old,newer)
        clickAndDeliver(Intent(shadowOf(old).savedIntent),"Erledigt")
        assertFalse(shadowOf(service).isStoppedBySelf)
    }
}
