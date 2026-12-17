package com.cztr.routinealarm

import android.Manifest
import android.app.ForegroundServiceStartNotAllowedException
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.util.Log
import java.util.UUID

class AlarmReceiver : BroadcastReceiver() {

    override fun onReceive(
        context: Context,
        intent: Intent
    ) {
        val captured = Intent(intent)
        val pending = goAsync()
        ScheduleState.dispatchStorage {
            try { receiveOnWorker(context.applicationContext, captured) } finally { pending?.finish() }
        }
    }

    private fun receiveOnWorker(context: Context, intent: Intent) {
        if (!ScheduleState.isDeliveryAllowed(context, intent)) return

        val recurring =
            intent.getBooleanExtra(
                AlarmScheduler.EXTRA_RECURRING,
                false
            )

        val eventId =
            intent.getStringExtra(
                AlarmScheduler.EXTRA_EVENT_ID
            )

        val event =
            if (
                recurring &&
                !eventId.isNullOrBlank()
            ) {
                runCatching { ScheduleRegistry.load(context).scheduledById(eventId) }.getOrNull()
            } else {
                null
            }

        if (recurring) {
            if (
                !ScheduleState.isEnabled(
                    context
                )
            ) {
                return
            }

            if (
                event == null ||
                !event.enabled
            ) {
                return
            }

            AlarmScheduler.scheduleEvent(
                context,
                event
            )
        }

        if (
            event != null &&
            TrainingSessionPlan.isStartEvent(
                event.id
            )
        ) {
            TrainingSessionService.start(
                context,
                event,
                intent
            )

            return
        }

        val title =
            event?.title
                ?: intent.getStringExtra(
                    AlarmScheduler.EXTRA_TITLE
                )
                ?: "RoutineAlarm"

        val spokenText =
            event?.spokenText
                ?: intent.getStringExtra(
                    AlarmScheduler.EXTRA_SPOKEN_TEXT
                )
                ?: title

        val mode =
            event?.mode?.name
                ?: intent.getStringExtra(
                    AlarmScheduler.EXTRA_MODE
                )
                ?: EventMode.ROUTINE.name

        val serviceIntent =
            Intent(
                context,
                AlarmService::class.java
            ).apply {
                data = intent.data
                putExtra(AlarmScheduler.EXTRA_RECURRING, recurring)
                if (intent.hasExtra(AlarmScheduler.EXTRA_ROUTINE_VERSION)) {
                    putExtra(AlarmScheduler.EXTRA_ROUTINE_VERSION, intent.getLongExtra(AlarmScheduler.EXTRA_ROUTINE_VERSION, -1))
                }
                if (intent.hasExtra(AlarmScheduler.EXTRA_ROUTINE_EPOCH)) {
                    putExtra(AlarmScheduler.EXTRA_ROUTINE_EPOCH, intent.getStringExtra(AlarmScheduler.EXTRA_ROUTINE_EPOCH))
                }
                if (intent.hasExtra(AlarmScheduler.EXTRA_RESTORE_GENERATION)) {
                    putExtra(AlarmScheduler.EXTRA_RESTORE_GENERATION,
                        intent.getStringExtra(AlarmScheduler.EXTRA_RESTORE_GENERATION))
                }

                putExtra(
                    AlarmScheduler.EXTRA_EVENT_ID,
                    eventId
                )

                putExtra(
                    AlarmScheduler.EXTRA_TITLE,
                    title
                )

                putExtra(
                    AlarmScheduler.EXTRA_SPOKEN_TEXT,
                    spokenText
                )

                putExtra(
                    AlarmScheduler.EXTRA_MODE,
                    mode
                )
            }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            // Permission for the NEXT recurring alarm is not authority for this delivery.
            if (!recurring && !AlarmScheduler.canScheduleExact(context)) {
                postInexactAlarmFallback(context, serviceIntent)
                return
            }
            try {
                context.startForegroundService(serviceIntent)
            } catch (exception: ForegroundServiceStartNotAllowedException) {
                if (recurring) throw exception
                postInexactAlarmFallback(context, serviceIntent)
            }
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            context.startForegroundService(serviceIntent)
        } else {
            context.startService(serviceIntent)
        }
    }

    private fun postInexactAlarmFallback(context: Context, admission: Intent) {
        if (!ScheduleState.isDeliveryAllowed(context, admission)) return
        val manager = context.getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED) {
            Log.w("RoutineAlarm", "Cannot show alarm fallback: notification permission denied")
            return
        }
        if (!manager.areNotificationsEnabled()) {
            Log.w("RoutineAlarm", "Cannot show alarm fallback: notifications disabled")
            return
        }
        val channelId = AlarmService.ROUTINE_CHANNEL_ID
        if (manager.getNotificationChannel(channelId) == null) {
            manager.createNotificationChannel(
                NotificationChannel(channelId, "RoutineAlarm Wecker", NotificationManager.IMPORTANCE_HIGH).apply {
                    description = "Wichtige RoutineAlarm Erinnerungen"
                    lockscreenVisibility = Notification.VISIBILITY_PUBLIC
                    enableVibration(true)
                }
            )
        }

        // Stable scheduling identity is NOT output identity: every post gets a fresh token.
        val token = UUID.randomUUID().toString()
        val screenIntent = Intent(admission).apply {
            setClass(context, AlarmActivity::class.java)
            putExtra(EXTRA_FALLBACK_SOURCE_URI, admission.dataString)
            removeExtra(AlarmService.EXTRA_OUTPUT_INSTANCE)
            putExtra(EXTRA_FALLBACK_OUTPUT, token)
            data = fallbackUri(token)
            flags = Intent.FLAG_ACTIVITY_NEW_TASK
        }
        val screen = PendingIntent.getActivity(
            context, 1002, screenIntent, PendingIntent.FLAG_IMMUTABLE
        )
        val notification = Notification.Builder(context, channelId)
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle("RoutineAlarm")
            .setContentText(admission.getStringExtra(AlarmScheduler.EXTRA_TITLE) ?: "RoutineAlarm")
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setCategory(Notification.CATEGORY_ALARM)
            .setOngoing(true)
            .setAutoCancel(false)
            .setContentIntent(screen)
            .setFullScreenIntent(screen, true)
            .build()
        manager.notify(fallbackTag(token), FALLBACK_NOTIFICATION_ID, notification)
    }

    companion object {
        internal const val EXTRA_FALLBACK_OUTPUT = "alarm_fallback_output"
        internal const val EXTRA_FALLBACK_SOURCE_URI = "alarm_fallback_source_uri"
        internal const val FALLBACK_NOTIFICATION_ID = 1002
        internal fun fallbackTag(token: String) = "alarm-fallback:$token"
        internal fun fallbackUri(token: String): Uri = Uri.parse("routinealarm://alarm-fallback/$token")

        internal fun isFallbackHandle(intent: Intent): Boolean =
            intent.hasExtra(EXTRA_FALLBACK_OUTPUT) ||
                (intent.data?.scheme == "routinealarm" && intent.data?.authority == "alarm-fallback")

        internal fun fallbackToken(intent: Intent): String? {
            val token = intent.getStringExtra(EXTRA_FALLBACK_OUTPUT) ?: return null
            val canonical = runCatching { UUID.fromString(token).toString() }.getOrNull()
            return token.takeIf { canonical == it && intent.data == fallbackUri(it) }
        }
    }
}
