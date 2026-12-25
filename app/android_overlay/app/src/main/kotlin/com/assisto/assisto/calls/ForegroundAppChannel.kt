package com.assisto.assisto.calls

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Process
import android.provider.Settings
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodChannel

/**
 * remote support (mockup 04 yes, owner 24 Dec) — "com.assisto/foreground_app".
 *
 * While the helped person SHARES her screen in a remote-support session,
 * Dart asks every ~300 ms which app is in front, so a bKash / Nagad / Rocket /
 * bank / card / password app is blacked out of the shared picture
 * (app/lib/remote_support/screen_guard.dart decides; the package name never
 * leaves this phone). Uses UsageStatsManager (the user-granted "Usage
 * access", PACKAGE_USAGE_STATS) — NOT an Accessibility service: Assisto
 * never reads or controls another app's screen (permanent owner rule; CI
 * guard app/test/remote_support_no_control_guard_test.dart).
 *
 *   hasAccess()        -> Bool    Usage access granted for Assisto
 *   openAccessSettings()-> Bool   opens Settings > Usage access (Assisto)
 *   foreground()       -> String? the package of the newest app that came
 *                                 to the front (last hour); "" when unknown;
 *                                 null without access
 * Handler only: nothing runs until Dart calls it.
 */
object ForegroundAppChannel {
    private const val NAME = "com.assisto/foreground_app"

    fun register(ctx: Context, messenger: BinaryMessenger) {
        val app = ctx.applicationContext
        MethodChannel(messenger, NAME).setMethodCallHandler { call, result ->
            try {
                when (call.method) {
                    "hasAccess" -> result.success(hasAccess(app))
                    "openAccessSettings" -> result.success(openSettings(app))
                    "foreground" -> result.success(if (hasAccess(app)) foreground(app) else null)
                    else -> result.notImplemented()
                }
            } catch (e: Throwable) {
                result.success(null)
            }
        }
    }

    @Suppress("DEPRECATION")
    fun hasAccess(ctx: Context): Boolean {
        return try {
            val ops = ctx.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ops.unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(), ctx.packageName)
            } else {
                ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(), ctx.packageName)
            }
            mode == AppOpsManager.MODE_ALLOWED
        } catch (e: Throwable) {
            false
        }
    }

    private fun openSettings(ctx: Context): Boolean {
        val pkg = Uri.parse("package:" + ctx.packageName)
        for (intent in listOf(
            Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS, pkg),
            Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))) {
            try {
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                ctx.startActivity(intent)
                return true
            } catch (e: Throwable) {
            }
        }
        return false
    }

    // the newest front app seen so far and where the last query ended: each
    // ~300 ms call reads only the events since then (cheap); the first call
    // looks back one hour so an app that stays in front is still known
    @Volatile private var lastPkg = ""
    @Volatile private var lastAt = 0L
    @Volatile private var queriedTo = 0L

    /** The newest RESUMED / MOVE_TO_FOREGROUND package ("" = unknown). */
    @Suppress("DEPRECATION")
    @Synchronized
    private fun foreground(ctx: Context): String {
        val usm = ctx.getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager
            ?: return ""
        val end = System.currentTimeMillis()
        val start = if (queriedTo > 0 && end - queriedTo < 3_600_000L)
            queriedTo - 2_000L else end - 3_600_000L
        val events = usm.queryEvents(start, end) ?: return lastPkg
        queriedTo = end
        val ev = UsageEvents.Event()
        while (events.hasNextEvent()) {
            events.getNextEvent(ev)
            val front = ev.eventType == UsageEvents.Event.MOVE_TO_FOREGROUND ||
                (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q &&
                    ev.eventType == UsageEvents.Event.ACTIVITY_RESUMED)
            if (front && ev.timeStamp >= lastAt) {
                lastPkg = ev.packageName ?: ""
                lastAt = ev.timeStamp
            }
        }
        return lastPkg
    }
}
