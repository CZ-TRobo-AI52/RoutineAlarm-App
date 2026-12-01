package com.cztr.routinealarm

import android.app.Application
import android.os.Handler
import android.os.Looper
import com.cztr.routinealarm.r52.R52Runtime
import com.cztr.routinealarm.r52.R52RuntimeCycleReport
import java.util.concurrent.Executors

class R52Application : Application() {
    private val worker = Executors.newSingleThreadExecutor { runnable ->
        Thread(runnable, "r52-cognitive-runtime").apply { isDaemon = true }
    }
    private val mainHandler = Handler(Looper.getMainLooper())

    fun runScheduleIntegrityAudit(callback: (Result<R52RuntimeCycleReport>) -> Unit) {
        worker.execute {
            val result = runCatching { R52Runtime.create(applicationContext).runScheduleIntegrityAudit() }
            mainHandler.post { callback(result) }
        }
    }

    override fun onTerminate() {
        worker.shutdownNow()
        super.onTerminate()
    }
}
