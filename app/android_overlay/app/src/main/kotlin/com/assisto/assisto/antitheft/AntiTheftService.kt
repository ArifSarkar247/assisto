package com.assisto.assisto.antitheft

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.net.ConnectivityManager
import android.os.BatteryManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.telephony.SubscriptionManager
import android.telephony.TelephonyManager
import org.json.JSONArray
import org.json.JSONObject
import java.io.OutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID
import kotlin.math.sqrt

/**
 * b6-antitheft — the opt-in, always-on Lost/Stolen foreground service.
 *
 * NOTHING here runs at app launch or via any ContentProvider. It is first
 * started ONLY from Dart (AntiTheftChannel.start) after the user turned
 * protection on and the server returned a scoped engine token. It stops when
 * the user turns protection off. at-heartbeat: while protection is ON (token
 * in prefs) it is brought BACK after an app update / reboot
 * (ShutdownReceiver -> restartFromBackground, RestartPolicy rules) and on
 * every app open (AntiTheftChannel.resume) — never re-recording the SIM
 * baseline. A permanent notification is shown the whole
 * time it runs (Android requires it for a foreground service, and it is the
 * honest thing to do).
 *
 * Responsibilities (all crash-guarded — a failure never takes the app down):
 *   * battery-aware heartbeat loop (HeartbeatPolicy) with the last location;
 *   * a conservative accelerometer snatch detector (sudden grab + run);
 *   * runtime receivers for airplane mode, connectivity, battery, SIM/phone
 *     state (on Android 8+ most implicit broadcasts reach only runtime-
 *     registered receivers, so we register them HERE while running);
 *   * a store-and-forward queue (AntiTheftQueue, SQLite) with dedupe; events
 *     captured offline are delivered with their ORIGINAL timestamps when
 *     connectivity returns.
 *
 * Honest limits: no app can block airplane mode or power-off. We detect them
 * and send the last location + time; brand locks (Samsung/Google) are the real
 * power-off defence and the app guides the user to enable them.
 */
class AntiTheftService : Service(), SensorEventListener {

    companion object {
        private const val CHANNEL_ID = "assisto_protection"
        private const val NOTIF_ID = 8440
        const val ACTION_START = "com.assisto.assisto.antitheft.START"
        const val ACTION_STOP = "com.assisto.assisto.antitheft.STOP"
        const val ACTION_FLUSH = "com.assisto.assisto.antitheft.FLUSH"
        const val ACTION_SNATCH = "com.assisto.assisto.antitheft.SNATCH" // internal
        // Re-read config + re-declare the foreground types. Sent ONLY from the
        // open app (AntiTheftChannel.configure), so adding the CAMERA type is
        // allowed (Android 11+/14 while-in-use rule).
        const val ACTION_RECONFIG = "com.assisto.assisto.antitheft.RECONFIG"
        // at-heartbeat: restart after an app update / reboot (background).
        // Never declares the CAMERA type; never re-records the SIM baseline.
        const val ACTION_RESTART = "com.assisto.assisto.antitheft.RESTART"
        // at100: the remote alarm notification's Stop button.
        const val ACTION_ALARM_STOP = "com.assisto.assisto.antitheft.ALARM_STOP"
        // sosat: SOS trigger settings changed in the open app
        const val ACTION_TRIGGERS_CHANGED = "com.assisto.assisto.antitheft.TRIGGERS_CHANGED"

        /** sosat: from the open app (AntiTheftChannel). Never throws. */
        fun triggersChanged(ctx: Context) {
            try {
                if (!running) return
                ctx.startService(Intent(ctx, AntiTheftService::class.java)
                    .setAction(ACTION_TRIGGERS_CHANGED))
            } catch (_: Throwable) {}
        }

        /** sosat: record a sensor trace (protection must be running). */
        fun recordTrace(seconds: Int, meta: Map<String, String>): Boolean = try {
            val s = instance
            if (s == null || !running) false
            else s.triggers?.startRecording(seconds, meta) ?: false
        } catch (_: Throwable) { false }
        private const val RESUME_NOTIF_ID = 8441

        @Volatile var running = false
            private set

        // The live service (null when not running). Used by the device-admin
        // receiver to ask for an intruder photo without starting anything.
        @Volatile private var instance: AntiTheftService? = null

        private const val PREFS = "assisto_antitheft_engine"
        private const val K_DEVICE_ID = "deviceId" // own-device

        // at-falsealarm: SIM baseline (SimBaseline.kt) in the engine prefs.
        // "sim_base" present = baseline recorded (may be "" = no SIM).
        private const val K_SIM_BASE = "sim_base"
        private const val K_SIM_SEEN = "sim_seen"
        // SIM state goes NOT_READY -> READY -> LOADED: evaluate this long
        // after the LAST SIM broadcast.
        private const val SIM_DEBOUNCE_MS = 8_000L
        private const val SIM_MAX_RETRIES = 6
        // No snatch detection right after protection is switched on / the
        // baseline is re-recorded (the owner is handling the phone).
        private const val SNATCH_GRACE_MS = 2 * 60_000L
        // Safety cap so a "quiet" that was never switched back off expires.
        private const val QUIET_MAX_MS = 15 * 60_000L

        // While the Always-on protection screen is visible (Dart setQuiet),
        // the owner is the one moving the phone: no snatch detection.
        @Volatile private var quietUntil = 0L

        // ---- antitheft-e2e: TEST-ONLY hooks (debuggable builds only) --------
        // The emulator E2E (integration_test/flows/antitheft_e2e_flow.dart)
        // replays labelled sensor traces into the REAL detector of the running
        // service and fakes a SIM swap. A release build is never debuggable:
        // every hook then refuses and changes nothing.
        fun isDebuggable(ctx: Context): Boolean = try {
            (ctx.applicationInfo.flags and
                android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0
        } catch (_: Throwable) { false }

        /** Fake SIM slot identities (SimBaseline.slotIdentity form); null =
         *  the real SIM again. Debug builds only. */
        @Volatile internal var debugSimSlots: List<String?>? = null
        /** antitheft-nine: wake-up pushes seen / the last remote switch result */
        @Volatile internal var pushWakes = 0L
        @Volatile internal var lastCmd = ""

        fun debugInject(ctx: Context, mags: List<Double>, dtMs: Int,
                        c: Map<String, Any?>, endGrace: Boolean): Map<String, Any?> {
            if (!isDebuggable(ctx)) return mapOf("refused" to "not_debuggable")
            val s = instance
            if (s == null || !running) return mapOf("refused" to "not_running")
            return s.injectTrace(mags, dtMs, c, endGrace)
        }

        fun debugSim(ctx: Context, slots: List<String?>?): Boolean {
            if (!isDebuggable(ctx)) return false
            debugSimSlots = slots
            try { instance?.scheduleSimCheck(500L) } catch (_: Throwable) {}
            return true
        }

        fun debugState(ctx: Context): Map<String, Any?> {
            if (!isDebuggable(ctx)) return mapOf("refused" to "not_debuggable")
            val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            val s = instance
            return mapOf(
                "running" to running,
                "halSamples" to (s?.halSamples ?: 0L),
                "sensitivity" to (s?.snatch?.sensitivity ?: ""),
                "simBase" to p.getString(K_SIM_BASE, null),
                "grabPendingMs" to grabPendingMs(ctx),
                "lostShown" to RemoteCommands.lostMessageShowing(ctx),
                "graceLeftMs" to (s?.let { maxOf(0L, it.snatchGraceUntil -
                    System.currentTimeMillis()) } ?: -1L),
                // antitheft-nine
                "alarmPlaying" to RemoteAlarm.playing,
                "pushWakes" to pushWakes,
                "wakeHolds" to EngineWake.holds,
                "wakeHeldMs" to EngineWake.heldMs,
                "beatAlarms" to (s?.beatAlarms ?: 0L),
                "intruderPhoto" to (s?.intruderPhoto ?: false),
                "snatchLock" to (s?.snatchLock ?: false),
                "photoTries" to (s?.photoTries ?: 0),
                "photoOk" to (s?.photoOk ?: 0),
                "photoErr" to (s?.photoErr ?: ""),
                "snapAsk" to (s?.snapAsk ?: "no_engine"),
                "camStep" to IntruderCamera.lastStep,
                "lastCmd" to lastCmd,
                "locEnabled" to LastLocation.locationEnabled(ctx),
                "locPermission" to LastLocation.hasPermission(ctx),
                "fixAgeS" to (LastLocation.best(ctx)?.let {
                    (System.currentTimeMillis() - it.timeMs) / 1000 } ?: -1L),
                "adminActive" to DeviceAdminLock.isActive(ctx),
                "interactive" to ((ctx.getSystemService(Context.POWER_SERVICE)
                    as? PowerManager)?.isInteractive ?: true),
                "deviceIdle" to (if (Build.VERSION.SDK_INT >= 23) ((ctx.getSystemService(
                    Context.POWER_SERVICE) as? PowerManager)?.isDeviceIdleMode ?: false) else false),
            )
        }

        fun setQuiet(on: Boolean) {
            quietUntil = if (on) System.currentTimeMillis() + QUIET_MAX_MS else 0L
        }

        // grab-guard: a grab detected on THIS phone waits for the owner's
        // "Was this you?" (SnatchPolicy.CONFIRM_WINDOW_MS) before it is sent.
        // The pending grab lives in the engine prefs (survives a restart).
        private const val K_GRAB_AT = "grab_pending_at"
        private const val K_GRAB_LOCKED = "grab_pending_locked"
        private const val K_GRAB_TITLE = "grabTitle"
        private const val K_GRAB_BODY = "grabBody"
        // flag-antitheft: v2 = vibrates (a channel's sound/vibration cannot
        // change after it is created, so a new id)
        private const val GRAB_CHANNEL_ID = "assisto_grab_check_v2"
        // antitheft-e2e (bug): was 8442 = RemoteCommands.LOST_NOTIF_ID, so a
        // grab check REPLACED the lock-screen "This phone is lost" message and
        // cancelling it 15 s later removed that message for good.
        private const val GRAB_NOTIF_ID = 8444
        private val grabLock = Any()

        /** bn/en texts of the local "Was this you?" notification (from the
         *  open app). Blank -> ignored. Never throws. */
        fun saveGrabTexts(ctx: Context, title: String?, body: String?) {
            try {
                if (title.isNullOrBlank()) return
                ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                    .putString(K_GRAB_TITLE, title)
                    .putString(K_GRAB_BODY, body ?: "").apply()
            } catch (_: Throwable) {}
        }

        /** ms left before the pending grab is sent; -1 = none pending. */
        fun grabPendingMs(ctx: Context): Int = try {
            val at = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .getLong(K_GRAB_AT, 0L)
            if (at <= 0L) -1 else
                (at + SnatchPolicy.CONFIRM_WINDOW_MS - System.currentTimeMillis())
                    .coerceIn(0L, SnatchPolicy.CONFIRM_WINDOW_MS).toInt()
        } catch (_: Throwable) { -1 }

        /** The owner confirmed it was him (the server verified the Security
         *  PIN first): drop the pending grab. true = it was still pending. */
        fun cancelGrab(ctx: Context): Boolean {
            val had = try {
                synchronized(grabLock) {
                    val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                    val pending = p.getLong(K_GRAB_AT, 0L) > 0L
                    if (pending) p.edit().remove(K_GRAB_AT).remove(K_GRAB_LOCKED).commit()
                    pending
                }
            } catch (_: Throwable) { false }
            cancelGrabNotif(ctx)
            try { instance?.dropGrabTimer() } catch (_: Throwable) {}
            return had
        }

        /** "No, it wasn't me": send the pending grab now. Never throws. */
        fun sendGrabNow(ctx: Context) {
            try {
                val svc = instance
                if (svc != null && running) svc.postCommitGrab() else flush(ctx)
            } catch (_: Throwable) {}
        }

        private fun cancelGrabNotif(ctx: Context) {
            try {
                (ctx.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager)
                    ?.cancel(GRAB_NOTIF_ID)
            } catch (_: Throwable) {}
        }

        private fun hasLocationPerm(ctx: Context): Boolean = try {
            ctx.checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION) ==
                android.content.pm.PackageManager.PERMISSION_GRANTED ||
                ctx.checkSelfPermission(android.Manifest.permission.ACCESS_COARSE_LOCATION) ==
                android.content.pm.PackageManager.PERMISSION_GRANTED
        } catch (_: Throwable) { false }

        /**
         * own-device: keep the app's hashed install id (sent as X-Device-Id
         * on every ingest/photo post, so the server knows the engine and the
         * app are the same phone). Blank/odd values are ignored. Never throws.
         */
        fun saveDeviceId(ctx: Context, id: String?) {
            try {
                val v = (id ?: "").trim()
                if (v.length < 8 || v.length > 128) return
                if (!v.all { (it in 'a'..'z') || (it in 'A'..'Z') || (it in '0'..'9') ||
                        it == '-' || it == '_' }) return
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                if (p.getString(K_DEVICE_ID, "") != v) {
                    p.edit().putString(K_DEVICE_ID, v).apply()
                }
            } catch (_: Throwable) {}
        }

        fun start(ctx: Context, token: String, apiBase: String,
                  config: JSONObject, title: String, body: String,
                  offLabel: String = "Turn off", rebaseline: Boolean = false): Boolean {
            // Android 14+: startForeground() with the location type throws
            // without that permission, and a startForegroundService() that
            // never reaches startForeground() kills the process. So we refuse
            // to start (false -> the UI shows the honest "not running" state)
            // unless the location type is actually allowed (at100: the
            // camera type is gone, so it can no longer stand in).
            if (Build.VERSION.SDK_INT >= 34 && !hasLocationPerm(ctx)) {
                return false
            }
            return try {
                val ed = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                // at-falsealarm: protection switched ON -> the SIM(s) in the
                // phone now are the owner's; re-record them silently. A
                // relaunch re-arm (flush) never passes this, so it compares.
                if (rebaseline) ed.remove(K_SIM_BASE).remove(K_SIM_SEEN)
                ed.putString("token", token)
                    .putString("api", apiBase)
                    .putString("config", config.toString())
                    .putString("title", title)
                    .putString("body", body)
                    .putString("offLabel", offLabel)
                    .apply()
                val i = Intent(ctx, AntiTheftService::class.java).setAction(ACTION_START)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    ctx.startForegroundService(i)
                } else {
                    ctx.startService(i)
                }
                true
            } catch (_: Throwable) {
                false
            }
        }

        private fun hasBackgroundLocationPerm(ctx: Context): Boolean = try {
            // literal string: the constant is API 29+ (below 29 there is no
            // separate background permission; RestartPolicy only asks on 34+)
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q &&
                ctx.checkSelfPermission("android.permission.ACCESS_BACKGROUND_LOCATION") ==
                android.content.pm.PackageManager.PERMISSION_GRANTED
        } catch (_: Throwable) { false }

        /** Is Android battery optimisation ON for Assisto? null = can't tell. */
        fun batteryOptimised(ctx: Context): Boolean? = try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                val pm = ctx.getSystemService(Context.POWER_SERVICE) as? PowerManager
                pm?.isIgnoringBatteryOptimizations(ctx.packageName)?.not()
            } else null
        } catch (_: Throwable) { null }

        /**
         * at-heartbeat: the owner opened Assisto (foreground). If protection
         * is ON (token in prefs) bring the engine back, or kick a check-in if
         * it is already running. This is start(..., rebaseline = false): the
         * SIM baseline recorded at switch-on is kept and compared. Fresh
         * localized texts from the open app replace the stored ones. Returns
         * false when protection is off or Android would refuse the start.
         */
        fun resume(ctx: Context, title: String?, body: String?, offLabel: String?,
                   resumeTitle: String?, resumeBody: String?): Boolean {
            return try {
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                val token = p.getString("token", "") ?: ""
                val api = p.getString("api", "") ?: ""
                if (token.isBlank() || api.isBlank()) return false
                val ed = p.edit()
                if (!resumeTitle.isNullOrBlank()) ed.putString("resumeTitle", resumeTitle)
                if (!resumeBody.isNullOrBlank()) ed.putString("resumeBody", resumeBody)
                ed.apply()
                try {
                    (ctx.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager)
                        ?.cancel(RESUME_NOTIF_ID)
                } catch (_: Throwable) {}
                if (running) {
                    flush(ctx)
                    // lostsim: re-compare the SIM(s) on every app open/resume.
                    // The SIM_STATE_CHANGED receiver can miss a swap (OEM
                    // battery savers); the comparison is idempotent (lastSeen),
                    // so a re-check never repeats an alert.
                    try { instance?.recheckSim() } catch (_: Throwable) {}
                    return true
                }
                val cfg = try { JSONObject(p.getString("config", "{}") ?: "{}") }
                    catch (_: Throwable) { JSONObject() }
                start(ctx, token, api, cfg,
                    if (title.isNullOrBlank()) (p.getString("title", "") ?: "") else title,
                    if (body.isNullOrBlank()) (p.getString("body", "") ?: "") else body,
                    if (offLabel.isNullOrBlank()) (p.getString("offLabel", "Turn off") ?: "Turn off")
                        else offLabel,
                    false) // rebaseline = false: keep the owner's SIM baseline
            } catch (_: Throwable) {
                false
            }
        }

        /**
         * at-heartbeat: called from ShutdownReceiver after MY_PACKAGE_REPLACED
         * or BOOT_COMPLETED while protection is ON. Starts the engine only
         * where Android allows it from the background (RestartPolicy);
         * otherwise posts a quiet "tap to resume" notification. Never throws.
         */
        fun restartFromBackground(ctx: Context, trigger: String): Boolean {
            return try {
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                val token = p.getString("token", "") ?: ""
                if (token.isBlank() || (p.getString("api", "") ?: "").isBlank()) return false
                if (running) return true
                val sdk = Build.VERSION.SDK_INT
                val bgLoc = hasBackgroundLocationPerm(ctx)
                // Android 14+: location is the only type we may use from here,
                // so the location permission itself must be held as well.
                val ok = RestartPolicy.canStart(trigger, sdk, bgLoc) &&
                    (sdk < 34 || hasLocationPerm(ctx))
                if (!ok) {
                    if (RestartPolicy.needsTapToResume(trigger, sdk, bgLoc) ||
                        trigger == RestartPolicy.PUSH) {
                        postTapToResume(ctx)
                    }
                    return false
                }
                val i = Intent(ctx, AntiTheftService::class.java).setAction(ACTION_RESTART)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    ctx.startForegroundService(i)
                } else {
                    ctx.startService(i)
                }
                true
            } catch (_: Throwable) {
                // e.g. ForegroundServiceStartNotAllowedException (QUICKBOOT on
                // Android 12+): resume on the next app open instead.
                try { postTapToResume(ctx) } catch (_: Throwable) {}
                false
            }
        }

        /** Quiet notification "Protection paused, tap to resume", in the
         *  texts the open app stored (bn/en). None stored -> nothing shown. */
        private fun postTapToResume(ctx: Context) {
            try {
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                val title = p.getString("resumeTitle", "") ?: ""
                val body = p.getString("resumeBody", "") ?: ""
                if (title.isBlank()) return
                val nm = ctx.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager
                    ?: return
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    nm.createNotificationChannel(NotificationChannel(
                        CHANNEL_ID, "Lost/Stolen protection",
                        NotificationManager.IMPORTANCE_LOW).apply { setShowBadge(false) })
                }
                val tap = ctx.packageManager.getLaunchIntentForPackage(ctx.packageName)
                val pi = if (tap != null) PendingIntent.getActivity(
                    ctx, 9, tap,
                    PendingIntent.FLAG_UPDATE_CURRENT or
                        (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
                            PendingIntent.FLAG_IMMUTABLE else 0)) else null
                val b = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
                    Notification.Builder(ctx, CHANNEL_ID) else
                    @Suppress("DEPRECATION") Notification.Builder(ctx)
                val n = b.setSmallIcon(ctx.applicationInfo.icon)
                    .setContentTitle(title)
                    .setContentText(body)
                    .setAutoCancel(true)
                    .also { if (pi != null) it.setContentIntent(pi) }
                    .build()
                nm.notify(RESUME_NOTIF_ID, n) // no POST_NOTIFICATIONS -> dropped, no crash
            } catch (_: Throwable) {
            }
        }

        fun stop(ctx: Context) {
            try {
                ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().clear().apply()
                // protection off: queued intruder photos are deleted on the phone
                IntruderVault.wipe(ctx)
                ctx.stopService(Intent(ctx, AntiTheftService::class.java))
            } catch (_: Throwable) {
            }
            running = false
        }

        fun flush(ctx: Context) {
            try {
                val i = Intent(ctx, AntiTheftService::class.java).setAction(ACTION_FLUSH)
                ctx.startService(i)
            } catch (_: Throwable) {
            }
        }

        /** antitheft2: phone is shutting down — if the engine runs, try to
         *  send the queue (incl. the shutdown event) right now on its worker
         *  thread. Starts nothing; never throws. */
        fun flushNowIfRunning() {
            try {
                val svc = instance ?: return
                if (running) svc.postFlush()
            } catch (_: Throwable) {}
        }

        /**
         * at100: a silent "at_command" FCM push (a remote switch is waiting on
         * the server). Running -> check in now. Not running -> start it only
         * where Android allows a background start (RestartPolicy.PUSH: a
         * high-priority FCM message is an allowed background-start reason;
         * Android 14+ still needs background location for the location type),
         * else the quiet "tap to resume" notification. The switch itself is
         * only ever read from the server's check-in response. Never throws.
         */
        fun onCommandPush(ctx: Context) {
            try {
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                if ((p.getString("token", "") ?: "").isBlank()) return
                // antitheft-nine: FCM's own wake lock ends when
                // onMessageReceived returns; the check-in that fetches the
                // command runs after that, on the worker thread.
                pushWakes++
                EngineWake.hold(ctx, EngineWake.PUSH_MS)
                val svc = instance
                if (svc != null && running) {
                    svc.postFlushFast()
                } else {
                    restartFromBackground(ctx, RestartPolicy.PUSH)
                }
            } catch (_: Throwable) {}
        }

        /**
         * at100: the intruder photo, ONLY while Assisto is open on screen —
         * the owner-consented front photo after wrong Security PINs typed in
         * the app (the server says when: intruder_snap). Android lets a
         * visible app use the camera; there is no background camera and no
         * camera foreground-service type. A shutter sound plays and the
         * camera privacy dot lights up — never covert. Returns false when
         * the engine is not running, the option is off or there is no camera.
         */
        fun inAppIntruder(ctx: Context): Boolean = try {
            val svc = instance
            if (svc != null && running) svc.postInAppIntruder() else false
        } catch (_: Throwable) { false }

        /** Owner changed settings in the open app: store + re-declare types. */
        fun configure(ctx: Context, config: JSONObject): Boolean {
            return try {
                val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                if ((p.getString("token", "") ?: "").isBlank()) return false
                p.edit().putString("config", config.toString()).apply()
                ctx.startService(
                    Intent(ctx, AntiTheftService::class.java).setAction(ACTION_RECONFIG))
                true
            } catch (_: Throwable) {
                false
            }
        }

        /**
         * Device-admin onPasswordFailed: the failed_unlock event is already
         * queued by the receiver. If the engine is running, it decides (on its
         * worker thread) whether this attempt reached the owner's threshold
         * and takes ONE intruder photo. Never starts the service, never throws.
         */
        fun onFailedUnlock(ctx: Context, count: Int) {
            try {
                val svc = instance
                if (svc != null && running) {
                    svc.postFailedUnlock(count)
                } else {
                    flush(ctx)
                }
            } catch (_: Throwable) {
            }
        }
    }

    private lateinit var worker: HandlerThread
    private lateinit var bg: Handler
    private val main = Handler(Looper.getMainLooper())
    private var queue: AntiTheftQueue? = null

    private var token = ""
    private var apiBase = ""
    private var notifTitle = "Assisto protection is on"
    private var notifBody = ""
    private var offLabel = "Turn off"
    private var snatchLock = false
    private var intruderPhoto = false   // opt-in (server default is off too)
    private var failThreshold = 3
    // Foreground-service types actually granted by startForeground (-1 = not
    // foreground yet). The camera is used only if CAMERA is in here (API 30+).
    private var fgTypes = -1
    private var lastPhotoAt = 0L
    // antitheft-nine: debug counters (debugState only)
    @Volatile internal var photoTries = 0
    @Volatile internal var photoOk = 0
    @Volatile internal var photoErr = ""
    @Volatile internal var snapAsk = ""
    // antitheft2: grab rules from the server config + live facts
    private var nightGuard = false
    private var homeWifi: Set<String> = emptySet()
    @Volatile private var wifiHashNow: String? = null
    @Volatile private var faceDownSince = 0L
    @Volatile private var faceDownStillUntil = 0L
    @Volatile private var lastFix: LastLocation.Fix? = null
    // antitheft2: store-and-forward retry (FlushPolicy) + one "battery about
    // to die" event per discharge
    private var retryAttempt = 0
    @Volatile private var criticalSent = false
    internal val flushRun = Runnable {
        try { doHeartbeat() } catch (_: Throwable) {}
    }
    // antitheft-nine: a check-in that does NOT first wait for a fresh fix
    // (wake-up push for a remote switch: the command matters, not the fix)
    private val flushFastRun = Runnable {
        try { doHeartbeat(waitFix = false) } catch (_: Throwable) {}
    }
    private val offlineCheck = Runnable {
        try {
            // still no network 20 s later -> a real "went offline"
            if (networkKind() == "none") {
                capture("offline", JSONObject().put("reason", "no_network"),
                    offlineAt.takeIf { it > 0L } ?: System.currentTimeMillis())
            }
        } catch (_: Throwable) {}
        offlineAt = 0L
    }
    @Volatile private var offlineAt = 0L

    private var sensorMgr: SensorManager? = null
    private val snatch = SnatchDetector()
    // sosat: lock-screen / power-button SOS + experimental fall detection
    // (inside THIS service; nothing new runs in the background)
    @Volatile private var triggers: SafetyTriggers? = null
    private var snatchType = -1
    private var rawRegistered = false
    private var lastSimReceiver: BroadcastReceiver? = null
    private var sysReceiver: BroadcastReceiver? = null
    @Volatile private var snatchGraceUntil = 0L
    // antitheft-e2e: real sensor samples seen (proves the listener is live)
    @Volatile private var halSamples = 0L
    @Volatile private var injectUntil = 0L
    // grab-guard: live facts for SnatchPolicy, kept by runtime receivers
    // (never a binder call per sensor sample).
    @Volatile private var screenOn = true
    @Volatile private var unlockedNow = false
    @Volatile private var lastUnlockAt = 0L
    @Volatile private var chargingNow = false
    @Volatile private var hourNow = 12
    @Volatile private var hourAt = 0L
    private val grabCommit = Runnable {
        try { commitGrab() } catch (_: Throwable) {}
    }
    private var simRetries = 0
    private val simCheck = Runnable {
        try { checkSim() } catch (_: Throwable) {}
    }

    private val heartbeatTick = object : Runnable {
        override fun run() {
            try { doHeartbeat() } catch (_: Throwable) {}
            val interval = currentIntervalMin()
            bg.removeCallbacks(this)
            bg.postDelayed(this, interval * 60_000L)
            scheduleBeatAlarm(interval)
        }
    }

    // antitheft-nine: the Handler above runs on the UPTIME clock, which
    // stops while a real phone's CPU sleeps (screen off; a foreground service
    // does not prevent that). An inexact ELAPSED_REALTIME_WAKEUP alarm (no
    // exact-alarm permission; Doze defers it to a maintenance window) wakes
    // the engine for the heartbeat if the Handler did not run in time.
    @Volatile internal var beatAlarms = 0L
    private var alarmMgr: AlarmManager? = null
    private val beatAlarm = AlarmManager.OnAlarmListener {
        try {
            beatAlarms++
            EngineWake.hold(applicationContext, EngineWake.BEAT_MS)
            heartbeatTick.run()
        } catch (_: Throwable) {}
    }

    private fun scheduleBeatAlarm(intervalMin: Int) {
        try {
            val am = alarmMgr ?: (getSystemService(Context.ALARM_SERVICE) as? AlarmManager)
                ?.also { alarmMgr = it } ?: return
            am.cancel(beatAlarm)
            // a minute after the Handler's turn: on an awake phone the
            // Handler wins and re-arms this alarm, so it never fires twice
            am.set(AlarmManager.ELAPSED_REALTIME_WAKEUP,
                SystemClock.elapsedRealtime() + (intervalMin + 1) * 60_000L,
                "assisto:antitheft-beat", beatAlarm, bg)
        } catch (_: Throwable) {}
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        try {
            if (intent?.action == ACTION_STOP) {
                stopSelf()
                return START_NOT_STICKY
            }
            // sosat: notification buttons (SOS / Cancel / I'm OK)
            if (running && triggers?.handle(intent) == true) return START_STICKY
            if (intent?.action == ACTION_TRIGGERS_CHANGED && running) {
                refreshRawSensor()
                ensureForeground(allowCamera = false) // SOS button on/off
                return START_STICKY
            }
            if (intent?.action == ACTION_ALARM_STOP) {
                // at100: whoever holds the phone may stop the remote alarm
                // (like Find Hub). Never stops protection.
                RemoteAlarm.stop(applicationContext)
                if (running) return START_STICKY
            }
            loadPrefs()
            // startForeground() only when needed: on the first start, or when
            // the open app (START / RECONFIG) asks to re-declare the types.
            // Never re-declared from a background flush (Android 14 would
            // reject a camera/location type from the background).
            if (fgTypes == -1 || intent?.action == ACTION_START ||
                intent?.action == ACTION_RECONFIG) {
                // at-heartbeat: a background (re)start (RESTART, or a sticky
                // restart with no intent) never declares CAMERA — not allowed
                // from BOOT_COMPLETED / the background on Android 14+.
                ensureForeground(allowCamera = intent != null &&
                    intent.action != null && intent.action != ACTION_RESTART)
            }
            if (token.isBlank()) {
                stopSelf()
                return START_NOT_STICKY
            }
            val fresh = !running
            if (!running) {
                startWorker()
                registerReceivers()
                startSnatch()
                instance = this
                running = true
            }
            if (fresh || intent?.action == ACTION_START) {
                snatchGraceUntil = System.currentTimeMillis() + SNATCH_GRACE_MS
            }
            // at-falsealarm: record the baseline (first arm / reinstall /
            // switched on again) or compare to it (re-arm after a restart).
            if (fresh || !hasSimBaseline()) scheduleSimCheck(2_000L)
            // Any start/flush intent kicks an immediate check-in + queue drain.
            // antitheft-nine: coalesced (repeated flush intents = ONE check-in)
            bg.removeCallbacks(flushRun)
            bg.post(flushRun)
            if (intent?.action == ACTION_SNATCH) {
                bg.post { onSnatchDetected() }
            }
            // sosat: a notification button that (re)started the service
            if (fresh) try { triggers?.handle(intent) } catch (_: Throwable) {}
        } catch (_: Throwable) {
            stopSelf()
        }
        // START_STICKY so the OS tries to bring protection back if it was
        // killed WHILE enabled (the token is in prefs). If the user turned it
        // off, prefs are cleared and onStartCommand stops immediately.
        return START_STICKY
    }

    private fun startWorker() {
        worker = HandlerThread("assisto-antitheft").apply { start() }
        bg = Handler(worker.looper)
        queue = AntiTheftQueue(this)
        try { triggers = SafetyTriggers(this, bg) } catch (_: Throwable) {}
        bg.post(heartbeatTick)
        // grab-guard: a grab still waiting from before a restart is sent when
        // its 60 s are up (or at once if they already are).
        try {
            val at = getSharedPreferences(PREFS, Context.MODE_PRIVATE).getLong(K_GRAB_AT, 0L)
            if (at > 0L) {
                val left = at + SnatchPolicy.CONFIRM_WINDOW_MS - System.currentTimeMillis()
                bg.postDelayed(grabCommit, left.coerceIn(0L, SnatchPolicy.CONFIRM_WINDOW_MS))
            }
        } catch (_: Throwable) {}
    }

    // ---- foreground notification ------------------------------------------

    private fun wantedTypes(allowCamera: Boolean): Int {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return 0
        var t = 0
        if (hasLocationPerm(this)) t = t or ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION
        // at100: NO camera foreground-service type any more (Play's FGS
        // policy allows it only for ongoing, user-visible camera use). The
        // intruder photo is taken only while Assisto is open (inAppIntruder).
        return t
    }

    /// play-fgs: the notification's "Turn off" button. It opens Assisto on the
    /// protection screen, where the owner switches protection off in the app —
    /// not a one-tap stop in the shade, which a thief holding the phone could
    /// use to disable the protection.
    private fun offAction(): Notification.Action? = try {
        val open = packageManager.getLaunchIntentForPackage(packageName)
            ?.putExtra("assisto_open", "antitheft_off")
            ?.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        if (open == null) null else {
            val flags = PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) PendingIntent.FLAG_IMMUTABLE else 0)
            val p = PendingIntent.getActivity(this, 7, open, flags)
            Notification.Action.Builder(
                null as android.graphics.drawable.Icon?, offLabel, p).build()
        }
    } catch (_: Throwable) { null }

    private fun ensureForeground(allowCamera: Boolean = true) {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(
                CHANNEL_ID, "Lost/Stolen protection",
                NotificationManager.IMPORTANCE_LOW
            ).apply { setShowBadge(false) }
            nm.createNotificationChannel(ch)
        }
        val tap = packageManager.getLaunchIntentForPackage(packageName)
        val pi = if (tap != null) PendingIntent.getActivity(
            this, 0, tap,
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
                PendingIntent.FLAG_IMMUTABLE else 0
        ) else null
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            Notification.Builder(this, CHANNEL_ID) else
            @Suppress("DEPRECATION") Notification.Builder(this)
        val n = builder
            .setSmallIcon(applicationInfo.icon)
            .setContentTitle(notifTitle)
            .setContentText(notifBody)
            .setOngoing(true)
            .also { if (pi != null) it.setContentIntent(pi) }
            .also { b -> SafetyTriggers.sosAction(this)?.let { b.addAction(it) } } // sosat
            .also { b -> offAction()?.let { b.addAction(it) } }
            .also { b ->
                // sosat: the SOS button must show on the lock screen
                if (SafetyTriggers.lockOn(this)) b.setVisibility(Notification.VISIBILITY_PUBLIC)
            }
            .build()
        val want = wantedTypes(allowCamera)
        // Try the location type, then (pre-Android-14 only, where types are
        // not permission-checked) the manifest default.
        val attempts = ArrayList<Int>()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && want != 0) {
            attempts.add(want)
        }
        for (t in attempts) {
            try {
                startForeground(NOTIF_ID, n, t)
                fgTypes = t
                return
            } catch (_: Throwable) {
            }
        }
        if (Build.VERSION.SDK_INT < 34) {
            try {
                startForeground(NOTIF_ID, n)
                fgTypes = 0
            } catch (_: Throwable) {
            }
        }
    }

    private fun loadPrefs() {
        val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        token = p.getString("token", "") ?: ""
        apiBase = p.getString("api", "") ?: ""
        notifTitle = p.getString("title", notifTitle) ?: notifTitle
        notifBody = p.getString("body", notifBody) ?: notifBody
        offLabel = p.getString("offLabel", offLabel) ?: offLabel
        try {
            val cfg = JSONObject(p.getString("config", "{}") ?: "{}")
            snatchLock = cfg.optBoolean("snatch_lock", false)
            intruderPhoto = cfg.optBoolean("intruder_photo", false)
            failThreshold = cfg.optInt("failed_unlock_threshold", 3).coerceIn(2, 10)
            nightGuard = cfg.optBoolean("night_guard", false)
            // flag-antitheft: the owner's grab sensitivity (low/normal/high)
            snatch.sensitivity = cfg.optString("snatch_sensitivity", SnatchSensitivity.NORMAL)
            val hw = HashSet<String>()
            cfg.optJSONArray("home_wifi")?.let { a ->
                for (i in 0 until a.length()) {
                    val h = a.optString(i, "")
                    if (h.length == 64) hw.add(h)
                }
            }
            homeWifi = hw
        } catch (_: Throwable) {
        }
    }

    /** antitheft2: newest fix we know (cached / ours); a fresh single
     *  request when it is older than [maxAgeMs]. Worker thread only. */
    private fun currentFix(maxAgeMs: Long, timeoutMs: Long): LastLocation.Fix? {
        return try {
            val now = System.currentTimeMillis()
            var c = LastLocation.best(applicationContext)
            val mine = lastFix
            if (mine != null && (c == null || mine.timeMs > c.timeMs)) c = mine
            if (c != null && now - c.timeMs <= maxAgeMs) return c
            if (timeoutMs <= 0L) return c
            val f = LastLocation.fresh(applicationContext, timeoutMs)
            val r = if (f != null && (c == null || f.timeMs >= c.timeMs)) f else c
            if (r != null) lastFix = r
            r
        } catch (_: Throwable) { lastFix }
    }

    private fun refreshWifi() {
        wifiHashNow = try {
            if (networkKind() == "wifi") WifiHash.current(applicationContext) else null
        } catch (_: Throwable) { null }
    }

    // ---- heartbeat + uploader ---------------------------------------------

    private fun batteryPct(): Int? = try {
        val bm = getSystemService(Context.BATTERY_SERVICE) as? BatteryManager
        bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)?.takeIf { it in 0..100 }
    } catch (_: Throwable) { null }

    private fun charging(): Boolean = try {
        val i = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        // antitheft-e2e: "on the charger" = PLUGGED (a cable is in). The
        // status alone can still say CHARGING / FULL just after the cable is
        // pulled — and a grab "on the charger" is ignored by design, so a
        // stale status would hide a real snatch of a just-unplugged phone.
        val plugged = i?.getIntExtra(BatteryManager.EXTRA_PLUGGED, -1) ?: -1
        val s = i?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        if (plugged >= 0) plugged != 0
        else s == BatteryManager.BATTERY_STATUS_CHARGING || s == BatteryManager.BATTERY_STATUS_FULL
    } catch (_: Throwable) { false }

    private fun lostMode(): Boolean =
        getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean("lost_mode", false)

    private fun currentIntervalMin(): Int =
        HeartbeatPolicy.intervalMin(batteryPct(), charging(), lostMode())

    private fun networkKind(): String = try {
        val cm = getSystemService(Context.CONNECTIVITY_SERVICE) as? ConnectivityManager
        @Suppress("DEPRECATION")
        val ni = cm?.activeNetworkInfo
        when {
            ni == null || !ni.isConnected -> "none"
            ni.type == ConnectivityManager.TYPE_WIFI -> "wifi"
            else -> "mobile"
        }
    } catch (_: Throwable) { "none" }

    private fun doHeartbeat(waitFix: Boolean = true) {
        val item = JSONObject()
            .put("id", "hb-" + System.currentTimeMillis())
            .put("kind", "heartbeat")
            .put("at", System.currentTimeMillis())
            .put("battery", batteryPct() ?: JSONObject.NULL)
            .put("network", networkKind())
            // at-heartbeat: the interval this phone uses now (battery-aware),
            // so the server waits the right time before "stopped checking in".
            .put("interval", currentIntervalMin())
            .put("charging", charging())
        // antitheft2: a real fix (fresh when the cached one is > 10 min
        // old) with its accuracy and the time it was taken.
        currentFix(10 * 60_000L, if (waitFix) 6_000L else 0L)?.let { f ->
            item.put("lat", f.lat).put("lng", f.lng).put("fix_at", f.timeMs)
            f.acc?.let { a -> item.put("acc", a.toDouble()) }
        }
        refreshWifi()
        wifiHashNow?.let { item.put("wifi", it) }
        val items = JSONArray().put(item)
        // append any queued offline events (oldest-first), then upload.
        var queuedSent = 0
        queue?.batchJson(99)?.let { q ->
            queuedSent = q.length()
            for (i in 0 until q.length()) items.put(q.get(i))
        }
        val ok = uploadIngest(items)
        if (running) uploadPhotos()
        // antitheft2: never wait for the next heartbeat (15-60 min) or the
        // next app open — retry with backoff while something is queued.
        try {
            val left = queue?.count() ?: 0
            if (ok) retryAttempt = 0
            if (FlushPolicy.scheduleRetry(ok, left)) {
                retryAttempt++
                bg.removeCallbacks(flushRun)
                bg.postDelayed(flushRun, FlushPolicy.retryDelayMs(retryAttempt))
            } else if (ok && left > 0 && queuedSent >= 99) {
                bg.removeCallbacks(flushRun)
                bg.postDelayed(flushRun, 2_000L) // a long backlog: next batch
            }
        } catch (_: Throwable) {}
    }

    // ---- intruder photo -----------------------------------------------------

    internal fun postFailedUnlock(count: Int) {
        try {
            if (!this::bg.isInitialized) return
            bg.post {
                try { onFailedUnlockBg(count) } catch (_: Throwable) {}
                try { doHeartbeat() } catch (_: Throwable) {}
            }
        } catch (_: Throwable) {
        }
    }

    /** Worker thread. at100: a wrong SCREEN-unlock (lock screen, Assisto
     *  in the background) is recorded as failed_unlock only — no photo:
     *  Android does not let a background app use the camera, and we no
     *  longer hold a camera foreground-service type. */
    private fun onFailedUnlockBg(count: Int) {
        // the photo-less failed_unlock is already queued by the receiver
    }

    /** at100: open-app intruder photo (see inAppIntruder). */
    internal fun postInAppIntruder(): Boolean {
        // antitheft-nine: say WHY no photo (debugState "snapAsk")
        snapAsk = when {
            !this::bg.isInitialized -> "no_worker"
            !intruderPhoto -> "option_off"
            !IntruderCamera.hasFrontCamera(this) -> "no_front_camera"
            !IntruderCamera.hasPermission(this) -> "no_camera_permission"
            else -> "posted"
        }
        if (snapAsk != "posted") return false
        bg.post {
            try { snapInApp() } catch (_: Throwable) {}
            try { doHeartbeat() } catch (_: Throwable) {}
        }
        return true
    }

    private fun snapInApp() {
        val now = System.currentTimeMillis()
        if (now - lastPhotoAt < 60_000L) { photoErr = "rate_limited"; return }
        lastPhotoAt = now
        // never covert: the system shutter sound (and Android's camera dot)
        try { android.media.MediaActionSound().play(android.media.MediaActionSound.SHUTTER_CLICK) } catch (_: Throwable) {}
        photoTries++
        val jpeg = IntruderCamera.captureJpeg(applicationContext)
        if (jpeg == null) { photoErr = "no_frame:" + IntruderCamera.lastStep; return }
        val cid = "intr-" + UUID.randomUUID().toString().take(12)
        val path = IntruderVault.seal(applicationContext, cid, jpeg)
        if (path == null) { photoErr = "seal"; return }
        // antitheft-nine: where the phone is NOW (fresh fix, as for a grab or
        // a SIM change), not only the last cached point
        val fix = currentFix(2 * 60_000L, 8_000L)
        val loc = if (fix != null) Pair(fix.lat, fix.lng) else LastLocation.get(applicationContext)
        val d = JSONObject().put("source", "in_app_wrong_pin")
        fix?.let { f -> d.put("fix_at", f.timeMs); f.acc?.let { a -> d.put("acc", a.toDouble()) } }
        queue?.add(cid, "intruder_photo", now, loc?.first, loc?.second, batteryPct(), d, path)
        photoOk++
        photoErr = ""
    }

    /** Upload up to 3 queued (encrypted) photos; keep them on a network error. */
    private fun uploadPhotos() {
        if (token.isBlank() || apiBase.isBlank()) return
        for (n in 0 until 3) {
            val row = queue?.nextPhotoRow() ?: return
            val path = row.photo ?: return
            val bytes = IntruderVault.open(applicationContext, path)
            if (bytes == null) { // unreadable (key lost / corrupt) -> drop it
                queue?.ack(listOf(row.cid))
                continue
            }
            val code = postPhoto(row, bytes)
            when {
                code in 200..299 -> queue?.ack(listOf(row.cid))
                code == 401 -> { stop(applicationContext); return }
                // 400 bad / 403 owner switched it off / 413 too big: permanent
                code == 400 || code == 403 || code == 413 -> queue?.ack(listOf(row.cid))
                else -> return // offline / 429 / 5xx: retry on a later heartbeat
            }
        }
    }

    private fun postPhoto(row: AntiTheftQueue.Row, jpeg: ByteArray): Int {
        var conn: HttpURLConnection? = null
        return try {
            val boundary = "assisto" + UUID.randomUUID().toString().replace("-", "")
            val url = URL(apiBase.trimEnd('/') + "/security/engine/photo")
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 10000
                readTimeout = 20000
                doOutput = true
                setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
                setRequestProperty("X-Assisto-Engine", token)
                deviceIdHeader()?.let { setRequestProperty("X-Device-Id", it) }
            }
            conn.outputStream.use { os: OutputStream ->
                fun field(name: String, value: String) {
                    os.write(("--$boundary\r\nContent-Disposition: form-data; name=\"$name\"" +
                        "\r\n\r\n$value\r\n").toByteArray(Charsets.UTF_8))
                }
                field("id", row.cid)
                field("at", row.at.toString())
                field("sent_at", nowIso())
                row.lat?.let { field("lat", it.toString()) }
                row.lng?.let { field("lng", it.toString()) }
                row.battery?.let { field("battery", it.toString()) }
                field("data", row.data)
                os.write(("--$boundary\r\nContent-Disposition: form-data; name=\"file\"; " +
                    "filename=\"intruder.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n")
                    .toByteArray(Charsets.UTF_8))
                os.write(jpeg)
                os.write("\r\n--$boundary--\r\n".toByteArray(Charsets.UTF_8))
            }
            conn.responseCode
        } catch (_: Throwable) {
            -1
        } finally {
            try { conn?.disconnect() } catch (_: Throwable) {}
        }
    }

    /** Queue an event; try to send immediately, keep it on failure.
     *  antitheft2: on the worker thread, with the best location (a fresh
     *  fix for low battery / grab / SIM / unlock events — airplane mode is
     *  sent at once with the last fix, the radio is about to go), its
     *  accuracy and fix time (data.acc / data.fix_at). */
    private fun capture(kind: String, data: JSONObject = JSONObject(),
                        atMs: Long = System.currentTimeMillis(), id: String? = null) {
        if (!this::bg.isInitialized) return
        bg.post {
            try {
                val cid = id ?: ("$kind-" + UUID.randomUUID().toString().take(12))
                val wantFresh = kind == "low_battery" || kind == "snatch" ||
                    kind == "sim_change" || kind == "failed_unlock" ||
                    kind == "sos_lockscreen" || kind == "sos_power" || kind == "fall"
                // antitheft-nine (speed bug): a grab / SOS used to wait up to
                // 8 s for a fresh fix, then the check-in waited up to 6 s more
                // -> the held grab reached the server ~14 s into its 15 s
                // window (family alert late, "Are you OK?" nearly over). Now
                // it goes AT ONCE with the best cached fix (its age is sent),
                // and a fresh fix follows in a second check-in.
                val urgent = kind == "snatch" || kind == "sos_lockscreen" ||
                    kind == "sos_power" || kind == "fall"
                val maxAge = if (wantFresh) 2 * 60_000L else 15 * 60_000L
                val fix = currentFix(maxAge, if (wantFresh && !urgent) 8_000L else 0L)
                if (fix != null) {
                    data.put("fix_at", fix.timeMs)
                    fix.acc?.let { a -> data.put("acc", a.toDouble()) }
                }
                queue?.add(cid, kind, atMs, fix?.lat, fix?.lng, batteryPct(), data)
                doHeartbeat(waitFix = !urgent)
                if (urgent && (fix == null || System.currentTimeMillis() - fix.timeMs > maxAge)) {
                    val f = LastLocation.fresh(applicationContext, 8_000L)
                    if (f != null && (fix == null || f.timeMs > fix.timeMs)) {
                        lastFix = f
                        doHeartbeat(waitFix = false) // carries the fresh fix
                    }
                }
            } catch (_: Throwable) {}
        }
    }

    /** sosat: an SOS trigger / fall event from SafetyTriggers (own id so
     *  "I'm OK" can name the fall). Never throws. */
    internal fun captureTrigger(kind: String, data: JSONObject, atMs: Long, id: String) {
        try { capture(kind, data, atMs, id) } catch (_: Throwable) {}
    }

    /** sosat: (un)register the RAW accelerometer the fall detector and the
     *  trace recorder need — only while one of them is on. */
    internal fun refreshRawSensor() {
        try {
            val sm = sensorMgr ?: return
            val want = triggers?.wantsRaw() == true && snatchType != Sensor.TYPE_ACCELEROMETER
            val raw = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER) ?: return
            if (want && !rawRegistered) {
                rawRegistered = sm.registerListener(this, raw, SensorManager.SENSOR_DELAY_GAME)
            } else if (!want && rawRegistered) {
                sm.unregisterListener(this, raw)
                rawRegistered = false
            }
        } catch (_: Throwable) {}
    }

    /** true = the server answered (whatever it said); false = no network. */
    private fun uploadIngest(items: JSONArray): Boolean {
        if (token.isBlank() || apiBase.isBlank() || items.length() == 0) return true
        val body = JSONObject()
            .put("sent_at", nowIso())
            .put("items", items)
        // at-heartbeat: a live fact the server's "went dark" rule uses (Doze /
        // battery saver can delay an optimised phone's heartbeats a lot).
        try {
            val caps = JSONObject()
            val opt = batteryOptimised(applicationContext)
            if (opt != null) caps.put("batteryOptimised", opt)
            // antitheft2: live location facts (what is missing, honestly)
            for ((k, v) in LastLocation.status(applicationContext)) {
                if (v is Boolean) caps.put(k, v)
            }
            if (caps.length() > 0) body.put("capabilities", caps)
        } catch (_: Throwable) {}
        val resp = postJson("/security/engine/ingest", body) ?: return false
        // 401 engine_revoked -> protection was turned off / token rotated: stop.
        if (resp.optBoolean("stop", false)) {
            stop(applicationContext)
            return true
        }
        val done = HashSet<String>()
        fun collect(key: String) {
            val a = resp.optJSONArray(key) ?: return
            for (i in 0 until a.length()) done.add(a.optString(i))
        }
        collect("accepted"); collect("duplicate")
        // antitheft2: a REJECTED item (bad kind / too old) is permanent —
        // drop it, or it would be re-sent forever.
        try {
            val rj = resp.optJSONArray("rejected")
            if (rj != null) for (i in 0 until rj.length()) {
                rj.optJSONObject(i)?.optString("id", "")?.let { if (it.isNotBlank()) done.add(it) }
            }
        } catch (_: Throwable) {}
        queue?.ack(done)
        // at-falsealarm: the owner said "It was me" -> re-record the baseline.
        try {
            if (resp.optJSONObject("config")?.optBoolean("rebaseline_sim", false) == true) {
                getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                    .remove(K_SIM_BASE).remove(K_SIM_SEEN).apply()
                snatchGraceUntil = System.currentTimeMillis() + SNATCH_GRACE_MS
                scheduleSimCheck(2_000L)
            }
        } catch (_: Throwable) {}
        // reflect server's lost_mode back into prefs for the interval policy
        try {
            val lost = resp.optBoolean("lost_mode", false)
            val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            if (p.getBoolean("lost_mode", false) && !lost) {
                // at100: lost mode turned off (owner + Security PIN) -> the
                // lock-screen "this phone is lost" message goes away.
                RemoteCommands.clearLostMessage(applicationContext)
            }
            p.edit().putBoolean("lost_mode", lost).apply()
        } catch (_: Throwable) {}
        // at100: remote switches waiting on the server (owner / trusted
        // contact). Each runs once; its honest result is queued and sent.
        try {
            resp.optJSONArray("commands")?.let { runCommands(it) }
        } catch (_: Throwable) {}
        // antitheft2: the server's grab rules (Night guard, home Wi-Fi)
        try {
            val cfg = resp.optJSONObject("config")
            if (cfg != null) {
                nightGuard = cfg.optBoolean("night_guard", nightGuard)
                // antitheft-nine (bug): like the sensitivity below, the
                // intruder photo, instant lock and wrong-unlock threshold
                // changed from ANOTHER device never reached a running engine
                // (it kept taking / not taking the photo until a restart).
                applySwitches(cfg)
                // antitheft-e2e (bug): the owner's grab sensitivity reached a
                // running engine ONLY from the open app on THIS phone; a
                // change from another device / the server never did, so the
                // phone kept judging grabs with the old level. Apply it from
                // every check-in and keep it for a restart.
                if (cfg.has("snatch_sensitivity")) {
                    val sens = SnatchSensitivity.clean(cfg.optString("snatch_sensitivity"))
                    if (sens != snatch.sensitivity) {
                        snatch.sensitivity = sens
                        val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                        val stored = try {
                            JSONObject(p.getString("config", "{}") ?: "{}")
                        } catch (_: Throwable) { JSONObject() }
                        p.edit().putString("config",
                            stored.put("snatch_sensitivity", sens).toString()).apply()
                    }
                }
                cfg.optJSONArray("home_wifi")?.let { a ->
                    val hw = HashSet<String>()
                    for (i in 0 until a.length()) {
                        val h = a.optString(i, "")
                        if (h.length == 64) hw.add(h)
                    }
                    homeWifi = hw
                }
            }
        } catch (_: Throwable) {}
        return true
    }

    /** antitheft-nine: the owner's switches from a check-in; kept for a restart. */
    private fun applySwitches(cfg: JSONObject) {
        try {
            val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            val stored = try {
                JSONObject(p.getString("config", "{}") ?: "{}")
            } catch (_: Throwable) { JSONObject() }
            var changed = false
            if (cfg.has("intruder_photo")) {
                val v = cfg.optBoolean("intruder_photo", false)
                if (v != intruderPhoto) { intruderPhoto = v; changed = true }
                stored.put("intruder_photo", v)
            }
            if (cfg.has("snatch_lock")) {
                val v = cfg.optBoolean("snatch_lock", false)
                if (v != snatchLock) { snatchLock = v; changed = true }
                stored.put("snatch_lock", v)
            }
            if (cfg.has("failed_unlock_threshold")) {
                val v = cfg.optInt("failed_unlock_threshold", failThreshold).coerceIn(2, 10)
                if (v != failThreshold) { failThreshold = v; changed = true }
                stored.put("failed_unlock_threshold", v)
            }
            if (changed) p.edit().putString("config", stored.toString()).apply()
        } catch (_: Throwable) {}
    }

    /** at100: worker thread. Run each new command once, queue its result. */
    private fun runCommands(arr: JSONArray) {
        if (arr.length() == 0) return
        val done = RemoteCommands.doneSet(applicationContext)
        var ran = 0
        for (i in 0 until arr.length()) {
            val c = arr.optJSONObject(i) ?: continue
            val id = c.optLong("id", 0L)
            val kind = c.optString("kind", "")
            if (!RemoteCommands.shouldRun(kind, id, done)) continue
            RemoteCommands.markDone(applicationContext, id)
            val (ok, detail) = RemoteCommands.run(applicationContext, c)
            lastCmd = "$kind:$detail"
            try {
                queue?.add("cmd-$id", "command_result", System.currentTimeMillis(),
                    null, null, batteryPct(),
                    JSONObject().put("command_id", id).put("ok", ok)
                        .put("detail", detail).put("kind", kind))
            } catch (_: Throwable) {}
            ran++
        }
        if (ran > 0) {
            // report the results right away (not at the next heartbeat)
            bg.removeCallbacks(flushRun)
            bg.postDelayed(flushRun, 1_500L)
        }
    }

    private fun nowIso(): String {
        return try {
            val sdf = java.text.SimpleDateFormat(
                "yyyy-MM-dd'T'HH:mm:ss'Z'", java.util.Locale.US)
            sdf.timeZone = java.util.TimeZone.getTimeZone("UTC")
            sdf.format(java.util.Date())
        } catch (_: Throwable) { "" }
    }

    /** own-device: the stored app install id (hashed), or null. */
    private fun deviceIdHeader(): String? = try {
        getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(K_DEVICE_ID, "")?.takeIf { it.isNotBlank() }
    } catch (_: Throwable) { null }

    private fun postJson(path: String, body: JSONObject): JSONObject? {
        var conn: HttpURLConnection? = null
        return try {
            val url = URL(apiBase.trimEnd('/') + path)
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 10000
                readTimeout = 15000
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
                setRequestProperty("X-Assisto-Engine", token)
                deviceIdHeader()?.let { setRequestProperty("X-Device-Id", it) }
            }
            conn.outputStream.use { os: OutputStream ->
                os.write(body.toString().toByteArray(Charsets.UTF_8))
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            JSONObject(text)
        } catch (_: Throwable) {
            null
        } finally {
            try { conn?.disconnect() } catch (_: Throwable) {}
        }
    }

    // ---- snatch detector ---------------------------------------------------

    private fun startSnatch() {
        // grab-guard: the starting facts; receivers keep them current.
        try {
            val pm = getSystemService(Context.POWER_SERVICE) as? PowerManager
            screenOn = pm?.isInteractive ?: true
            unlockedNow = screenOn && screenUnlocked()
            chargingNow = charging()
        } catch (_: Throwable) {}
        try {
            sensorMgr = getSystemService(Context.SENSOR_SERVICE) as? SensorManager
            val s = sensorMgr?.getDefaultSensor(Sensor.TYPE_LINEAR_ACCELERATION)
                ?: sensorMgr?.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
            if (s != null) {
                sensorMgr?.registerListener(this, s, SensorManager.SENSOR_DELAY_GAME)
                snatchType = s.type
            }
            refreshRawSensor() // sosat: fall detection / trace recorder
            // antitheft2: gravity tells "lying face-down" (cheap, low rate)
            sensorMgr?.getDefaultSensor(Sensor.TYPE_GRAVITY)?.let { g ->
                sensorMgr?.registerListener(this, g, SensorManager.SENSOR_DELAY_NORMAL)
            }
        } catch (_: Throwable) {
        }
    }

    /**
     * antitheft-e2e (debug builds only, main thread like onSensorChanged):
     * replay linear-acceleration magnitudes at [dtMs] into the real
     * detector with the trace's context, then the REAL path on a fire
     * (onSnatchDetected -> "Are you OK?" -> pending grab to the server).
     * Real sensor samples are ignored meanwhile. [endGrace] ends the
     * 2-minute just-armed grace (asserted separately by the flow).
     */
    internal fun injectTrace(mags: List<Double>, dtMs: Int, c: Map<String, Any?>,
                             endGrace: Boolean): Map<String, Any?> {
        if (endGrace) snatchGraceUntil = 0L
        if (snatchSuppressed()) return mapOf("fired" to false, "suppressed" to true)
        val dt = dtMs.coerceIn(5, 200).toLong()
        val inUse = c["inUse"] == true
        val screen = (c["screenOn"] as? Boolean) ?: inUse
        val hour = (c["hour"] as? Number)?.toInt() ?: 12
        val t0 = System.currentTimeMillis()
        injectUntil = t0 + mags.size * dt + 1_000L
        hourNow = hour
        hourAt = t0 + 10 * 60_000L // keep the trace's hour for the grab facts
        snatch.reset()
        snatch.clearCooldown()
        var fired = false
        for ((i, m) in mags.withIndex()) {
            val t = t0 + i * dt
            val ctx = SnatchContext(charging = false, screenOn = screen, unlocked = inUse,
                msSinceUnlock = if (inUse) 300_000L + i * dt else null, hour = hour,
                faceDown = false, onHomeWifi = false, nightGuard = nightGuard)
            if (snatch.onSample(m, t, ctx)) { fired = true; break }
        }
        snatch.reset()
        snatch.clearCooldown()
        if (fired) onSnatchDetected()
        return mapOf("fired" to fired, "suppressed" to false,
            "sensitivity" to snatch.sensitivity,
            "features" to (if (fired) HashMap<String, Any>(snatch.lastFeatures) else HashMap<String, Any>()))
    }

    /** Owner is handling the phone: setup screen open or just armed. */
    private fun snatchSuppressed(): Boolean {
        val now = System.currentTimeMillis()
        return now < snatchGraceUntil || now < quietUntil
    }

    override fun onSensorChanged(event: SensorEvent?) {
        try {
            if (event == null) return
            if (event.sensor.type == Sensor.TYPE_GRAVITY) {
                onGravity(event.values[2])
                return
            }
            if (event.sensor.type == Sensor.TYPE_ACCELEROMETER) {
                // sosat: fall / recorder see every raw sample (even while the
                // protection screen is open — a fall is a fall)
                try {
                    triggers?.onRawAccel(event.values[0], event.values[1],
                        event.values[2], System.currentTimeMillis())
                } catch (_: Throwable) {}
                // a raw sensor registered only for the fall detector must
                // not feed the snatch detector twice
                if (snatchType != Sensor.TYPE_ACCELEROMETER) return
            }
            halSamples++
            // antitheft-e2e: a debug trace is being replayed into the detector
            if (System.currentTimeMillis() < injectUntil) return
            if (snatchSuppressed()) { snatch.reset(); return }
            var x = event.values[0]; var y = event.values[1]; var z = event.values[2]
            // For a raw accelerometer, remove ~gravity so magnitude ~0 at rest.
            if (event.sensor.type == Sensor.TYPE_ACCELEROMETER) {
                val m = sqrt((x * x + y * y + z * z).toDouble())
                val mag = Math.abs(m - SensorManager.GRAVITY_EARTH)
                val now = System.currentTimeMillis()
                if (snatch.onSample(mag, now, snatchContext(now))) {
                    onSnatchDetected()
                }
                return
            }
            val mag = sqrt((x * x + y * y + z * z).toDouble())
            val now = System.currentTimeMillis()
            if (snatch.onSample(mag, now, snatchContext(now))) {
                onSnatchDetected()
            }
        } catch (_: Throwable) {
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    /** antitheft2: screen-down = gravity on -z. "Still" face-down for
     *  REST_MS; kept 2 s after it ends (the grab itself tilts the phone). */
    private fun onGravity(z: Float) {
        val now = System.currentTimeMillis()
        if (z < -7.0f) {
            if (faceDownSince == 0L) faceDownSince = now
        } else {
            if (faceDownSince > 0L && now - faceDownSince >= SnatchPolicy.REST_MS) {
                faceDownStillUntil = now + 2_000L
            }
            faceDownSince = 0L
        }
    }

    private fun faceDownNow(now: Long): Boolean =
        (faceDownSince > 0L && now - faceDownSince >= SnatchPolicy.REST_MS) ||
            now < faceDownStillUntil

    private fun screenUnlocked(): Boolean = try {
        val km = getSystemService(Context.KEYGUARD_SERVICE)
                as? android.app.KeyguardManager
        km != null && !km.isKeyguardLocked
    } catch (_: Throwable) { true }

    /** grab-guard: the facts SnatchPolicy decides on (cached, cheap). */
    private fun snatchContext(now: Long): SnatchContext {
        if (now - hourAt > 60_000L) {
            try {
                hourNow = java.util.Calendar.getInstance()
                    .get(java.util.Calendar.HOUR_OF_DAY)
            } catch (_: Throwable) {}
            hourAt = now
        }
        val since = if (lastUnlockAt > 0L) now - lastUnlockAt else null
        val wifi = wifiHashNow
        return SnatchContext(chargingNow, screenOn, unlockedNow, since, hourNow,
            faceDownNow(now), wifi != null && homeWifi.contains(wifi), nightGuard)
    }

    private fun onSnatchDetected() {
        try {
            // antitheft-nine: a screen-off grab must reach the server before
            // the CPU sleeps (the server escalates only what it has)
            EngineWake.hold(applicationContext, EngineWake.GRAB_MS)
            var locked = false
            // optional instant lock via the existing device admin (honest: only
            // if admin is active; we never claim a lock we didn't do).
            if (snatchLock) {
                locked = DeviceAdminLock.lockNow(applicationContext)
            }
            bg.post { try { beginGrabCheck(locked) } catch (_: Throwable) {} }
        } catch (_: Throwable) {
        }
    }

    /**
     * grab-guard (owner 25 Oct): on the OWN phone a grab first asks "Was this
     * you?" — a heads-up notification; the app shows the PIN dialog when it is
     * opened. Not answered within SnatchPolicy.CONFIRM_WINDOW_MS -> sent as
     * usual (family alerted). No texts stored yet -> sent at once (as before).
     */
    /** antitheft2: the facts the SERVER re-checks (charging, face-down,
     *  night at home) — a second line behind SnatchPolicy. */
    private fun grabFacts(locked: Boolean): JSONObject {
        val d = JSONObject().put("locked", locked)
        try {
            val now = System.currentTimeMillis()
            d.put("charging", chargingNow)
            d.put("face_down_still", faceDownNow(now))
            d.put("hour", hourNow)
            wifiHashNow?.let { d.put("wifi", it) }
            // flag-antitheft: the motion numbers of the pattern (no location,
            // no audio) so the server re-checks it with the owner's setting
            // and real precision can be measured.
            d.put("screen_on", screenOn)
            for ((k, v) in snatch.lastFeatures) {
                d.put(k, if (v is List<*>) JSONArray(v) else v)
            }
        } catch (_: Throwable) {}
        return d
    }

    /** flag-antitheft: the owner unlocked the phone with its own SECURE
     *  screen lock inside the window -> tell the server (snatch_cleared,
     *  reason owner_unlock: the held grab is dropped, the family never
     *  hears of it) and end the local window. No secure lock -> nothing. */
    private fun ownerUnlockDuringGrab(unlockAt: Long) {
        val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val grabAt = p.getLong(K_GRAB_AT, 0L)
        if (grabAt <= 0L) return
        val secure = try {
            val km = getSystemService(Context.KEYGUARD_SERVICE)
                as? android.app.KeyguardManager
            km != null && (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
                km.isDeviceSecure else km.isKeyguardSecure)
        } catch (_: Throwable) { false }
        if (!GrabCancel.ownerUnlockCancels(grabAt, unlockAt, secure)) return
        capture("snatch_cleared", JSONObject().put("reason", "owner_unlock")
            .put("grab_at", grabAt))
        postCommitGrab()
    }

    private fun beginGrabCheck(locked: Boolean) {
        val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val title = p.getString(K_GRAB_TITLE, "") ?: ""
        val facts = grabFacts(locked)
        if (title.isBlank()) {
            capture("snatch", facts)
            return
        }
        val at = System.currentTimeMillis()
        synchronized(grabLock) {
            if (p.getLong(K_GRAB_AT, 0L) > 0L) return // one at a time
            p.edit().putLong(K_GRAB_AT, at)
                .putBoolean(K_GRAB_LOCKED, locked).commit()
        }
        // antitheft2 (owner 27 Oct): the grab reaches the SERVER at once,
        // marked "pending". The server holds it for the "Are you OK?"
        // window and escalates it to the trusted contacts itself — even if
        // the phone is switched off meanwhile.
        capture("snatch", facts.put("confirm", "pending"), at)
        postGrabNotif(title, p.getString(K_GRAB_BODY, "") ?: "")
        bg.removeCallbacks(grabCommit)
        bg.postDelayed(grabCommit, SnatchPolicy.CONFIRM_WINDOW_MS)
    }

    /** Worker thread: the local "Are you OK?" window ended (answered or
     *  not) — clear it; the server already has the grab and decides. */
    private fun commitGrab() {
        synchronized(grabLock) {
            val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            if (p.getLong(K_GRAB_AT, 0L) <= 0L) return
            p.edit().remove(K_GRAB_AT).remove(K_GRAB_LOCKED).commit()
        }
        cancelGrabNotif(applicationContext)
    }

    fun postCommitGrab() {
        if (!this::bg.isInitialized) return
        bg.removeCallbacks(grabCommit)
        bg.post(grabCommit)
        bg.post(flushRun) // make sure the pending grab reached the server
    }

    fun postFlush() {
        // antitheft-nine: coalesce — many asks in a row (app resume, pushes)
        // used to queue one full check-in EACH (with a fix wait) and starve
        // the worker (a photo / grab waited behind them)
        if (this::bg.isInitialized) { bg.removeCallbacks(flushRun); bg.post(flushRun) }
    }

    fun postFlushFast() {
        if (this::bg.isInitialized) { bg.removeCallbacks(flushFastRun); bg.post(flushFastRun) }
    }

    fun dropGrabTimer() {
        if (this::bg.isInitialized) bg.removeCallbacks(grabCommit)
    }

    private fun postGrabNotif(title: String, body: String) {
        try {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager
                ?: return
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                nm.createNotificationChannel(NotificationChannel(
                    GRAB_CHANNEL_ID, title, NotificationManager.IMPORTANCE_HIGH).apply {
                    enableVibration(true)
                    vibrationPattern = longArrayOf(0, 400, 200, 400, 200, 400)
                })
            }
            val tap = packageManager.getLaunchIntentForPackage(packageName)
            val pi = if (tap != null) PendingIntent.getActivity(
                this, 10, tap,
                PendingIntent.FLAG_UPDATE_CURRENT or
                    (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M)
                        PendingIntent.FLAG_IMMUTABLE else 0)) else null
            val b = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
                Notification.Builder(this, GRAB_CHANNEL_ID) else
                @Suppress("DEPRECATION") Notification.Builder(this)
            b.setSmallIcon(applicationInfo.icon)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true)
            if (pi != null) b.setContentIntent(pi)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                b.setTimeoutAfter(SnatchPolicy.CONFIRM_WINDOW_MS)
            } else {
                // API 24-25 heads-up: high priority + sound/vibration
                @Suppress("DEPRECATION")
                b.setPriority(Notification.PRIORITY_HIGH)
                    .setDefaults(Notification.DEFAULT_ALL)
            }
            nm.notify(GRAB_NOTIF_ID, b.build()) // no POST_NOTIFICATIONS -> dropped
        } catch (_: Throwable) {
        }
    }

    // ---- runtime receivers (airplane / connectivity / battery / SIM) -------

    private fun registerReceivers() {
        try {
            val f = IntentFilter().apply {
                addAction(Intent.ACTION_AIRPLANE_MODE_CHANGED)
                addAction("android.intent.action.SIM_STATE_CHANGED")
                addAction(Intent.ACTION_BATTERY_LOW)
                @Suppress("DEPRECATION")
                addAction(ConnectivityManager.CONNECTIVITY_ACTION)
                // grab-guard: SnatchPolicy facts (screen / unlock / charger)
                addAction(Intent.ACTION_SCREEN_ON)
                addAction(Intent.ACTION_SCREEN_OFF)
                addAction(Intent.ACTION_USER_PRESENT)
                addAction(Intent.ACTION_POWER_CONNECTED)
                addAction(Intent.ACTION_POWER_DISCONNECTED)
                // antitheft2: catch "battery about to die" (<= 5 %) once
                addAction(Intent.ACTION_BATTERY_CHANGED)
            }
            sysReceiver = object : BroadcastReceiver() {
                override fun onReceive(c: Context?, i: Intent?) {
                    // SIM_STATE_CHANGED and CONNECTIVITY_ACTION are STICKY:
                    // registering delivers the CURRENT state at once. That is
                    // not an event (it reported the owner's own SIM as a
                    // "SIM change" seconds after arming). Ignore it.
                    try { if (isInitialStickyBroadcast()) return } catch (_: Throwable) {}
                    try { onSystemEvent(i) } catch (_: Throwable) {}
                }
            }
            registerReceiver(sysReceiver, f)
        } catch (_: Throwable) {
        }
    }

    private fun onSystemEvent(i: Intent?) {
        when (i?.action) {
            // grab-guard: state only — never an event, never a network call
            Intent.ACTION_SCREEN_ON -> {
                triggers?.onScreenToggle(System.currentTimeMillis()) // sosat
                screenOn = true
                unlockedNow = screenUnlocked() // no screen lock -> unlocked
                if (unlockedNow) lastUnlockAt = System.currentTimeMillis()
            }
            Intent.ACTION_SCREEN_OFF -> {
                triggers?.onScreenToggle(System.currentTimeMillis()) // sosat
                screenOn = false; unlockedNow = false
            }
            Intent.ACTION_USER_PRESENT -> {
                unlockedNow = true
                lastUnlockAt = System.currentTimeMillis()
                // flag-antitheft: unlocked with the OWN secure lock during
                // "Are you OK?" -> the owner has it; the held grab is dropped
                try { ownerUnlockDuringGrab(lastUnlockAt) } catch (_: Throwable) {}
                // fcelder: an unlock is a sign of life for an opted-in Silent
                // Watch (kept on this phone only; no-op when not opted in)
                try {
                    com.assisto.assisto.silentwatch.SilentWatch.record(this, lastUnlockAt, true)
                } catch (_: Throwable) {}
            }
            Intent.ACTION_POWER_CONNECTED -> { chargingNow = true; criticalSent = false }
            Intent.ACTION_POWER_DISCONNECTED -> chargingNow = false
            Intent.ACTION_BATTERY_CHANGED -> {
                val level = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
                val scale = i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
                val pct = if (level >= 0 && scale > 0) level * 100 / scale else -1
                if (pct in 0..5 && !chargingNow && !criticalSent) {
                    criticalSent = true
                    capture("low_battery", JSONObject().put("battery", pct)
                        .put("critical", true))
                }
            }
            Intent.ACTION_AIRPLANE_MODE_CHANGED -> {
                val on = i.getBooleanExtra("state", false)
                if (on) capture("offline", JSONObject().put("reason", "airplane"))
            }
            Intent.ACTION_BATTERY_LOW ->
                capture("low_battery", JSONObject().put("battery", batteryPct() ?: -1))
            // Debounced; compared to the owner's baseline in checkSim().
            "android.intent.action.SIM_STATE_CHANGED" -> scheduleSimCheck(SIM_DEBOUNCE_MS)
            else -> {
                if (!this::bg.isInitialized) return
                if (networkKind() == "none") {
                    // antitheft2: a 2-second Wi-Fi->mobile switch is not
                    // "offline" — confirm after 20 s (original time kept).
                    if (offlineAt == 0L) offlineAt = System.currentTimeMillis()
                    bg.removeCallbacks(offlineCheck)
                    bg.postDelayed(offlineCheck, 20_000L)
                } else {
                    offlineAt = 0L
                    bg.removeCallbacks(offlineCheck)
                    // antitheft2 (owner 27 Oct: alerts 2-3 h late): back
                    // online -> send the queue NOW, not at the next
                    // heartbeat / app open.
                    bg.post {
                        try {
                            refreshWifi()
                            val queued = queue?.count() ?: 0
                            if (FlushPolicy.flushOnConnectivity(true, queued)) {
                                retryAttempt = 0
                                bg.removeCallbacks(flushRun)
                                bg.postDelayed(flushRun, FlushPolicy.CONNECTIVITY_DELAY_MS)
                            }
                        } catch (_: Throwable) {}
                    }
                }
            }
        }
    }

    // ---- SIM baseline (at-falsealarm) -------------------------------------

    private fun hasSimBaseline(): Boolean = try {
        getSharedPreferences(PREFS, Context.MODE_PRIVATE).contains(K_SIM_BASE)
    } catch (_: Throwable) { false }

    /** lostsim: app open/resume -> compare to the baseline again (only when
     *  a baseline exists; recording one stays the arming path's job). */
    internal fun recheckSim() {
        if (!hasSimBaseline()) return
        scheduleSimCheck(SIM_DEBOUNCE_MS)
    }

    private fun scheduleSimCheck(delayMs: Long) {
        try {
            if (!this::bg.isInitialized) return
            simRetries = 0
            bg.removeCallbacks(simCheck)
            bg.postDelayed(simCheck, delayMs)
        } catch (_: Throwable) {}
    }

    /** One identity per SIM slot (see SimBaseline). No new permissions:
     *  getSimState(slot), getSubscriptionIds(slot) and simOperator are all
     *  readable without READ_PHONE_STATE. */
    private fun readSimSlots(): List<String?> {
        debugSimSlots?.let { if (isDebuggable(this)) return it }
        val tm = getSystemService(Context.TELEPHONY_SERVICE) as? TelephonyManager
            ?: return listOf(null)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            try {
                val sm = getSystemService(Context.TELEPHONY_SUBSCRIPTION_SERVICE)
                    as? SubscriptionManager
                if (sm != null) {
                    val n = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R)
                        tm.activeModemCount else @Suppress("DEPRECATION") tm.phoneCount
                    val out = ArrayList<String?>()
                    for (slot in 0 until n.coerceIn(1, 4)) {
                        val state = tm.getSimState(slot)
                        @Suppress("DEPRECATION")
                        val ids = sm.getSubscriptionIds(slot) ?: IntArray(0)
                        val sub = ids.firstOrNull { it >= 0 }
                        val op = if (sub != null)
                            tm.createForSubscriptionId(sub).simOperator else null
                        out.add(SimBaseline.slotIdentity(state, ids, op))
                    }
                    return out
                }
            } catch (_: Throwable) {
                // vendor quirk: fall through to the default-SIM reading
            }
        }
        return try {
            listOf(SimBaseline.slotIdentity(tm.simState, null, tm.simOperator))
        } catch (_: Throwable) { listOf(null) }
    }

    /** Worker thread: record the baseline silently, or compare to it. */
    private fun checkSim() {
        val current = SimBaseline.snapshot(readSimSlots())
        if (current == null) {
            // still NOT_READY / locked / unreadable: look again a bit later,
            // never guess (a guess would be a false alarm).
            if (simRetries < SIM_MAX_RETRIES) {
                simRetries++
                bg.postDelayed(simCheck, SIM_DEBOUNCE_MS)
            }
            return
        }
        val p = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val enc = SimBaseline.encode(current)
        if (!p.contains(K_SIM_BASE)) {
            p.edit().putString(K_SIM_BASE, enc).putString(K_SIM_SEEN, enc).apply()
            return // baseline recorded silently — never an alert
        }
        val baseline = SimBaseline.decode(p.getString(K_SIM_BASE, ""))
        val seen = if (p.contains(K_SIM_SEEN))
            SimBaseline.decode(p.getString(K_SIM_SEEN, "")) else baseline
        val v = SimBaseline.evaluate(baseline, seen, current)
        p.edit().putString(K_SIM_SEEN, enc).apply()
        val kind = v.alert ?: return
        val data = JSONObject()
            .put("state", kind)
            .put("v", 2) // baseline-aware engine (server trusts it at arming)
            .put("inserted", v.inserted.size)
            .put("removed", v.removed.size)
        if (kind == "inserted") {
            SimInfo.carrier(applicationContext)?.let { data.put("carrier", it) }
        }
        capture("sim_change", data)
    }

    override fun onDestroy() {
        running = false
        if (instance === this) instance = null
        try { sensorMgr?.unregisterListener(this) } catch (_: Throwable) {}
        try { sysReceiver?.let { unregisterReceiver(it) } } catch (_: Throwable) {}
        try { alarmMgr?.cancel(beatAlarm) } catch (_: Throwable) {}
        try { if (this::bg.isInitialized) bg.removeCallbacksAndMessages(null) } catch (_: Throwable) {}
        try { if (this::worker.isInitialized) worker.quitSafely() } catch (_: Throwable) {}
        super.onDestroy()
    }
}
