package com.assisto.assisto

import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.media.MediaPlayer
import android.media.RingtoneManager
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import org.json.JSONObject
import android.os.Vibrator
import android.os.VibratorManager
import android.os.VibrationEffect
import android.provider.Settings
import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/**
 * Hosts the #80 lost/stolen device-admin MethodChannel.
 *
 * NOTE: this OVERWRITES the default MainActivity that `flutter create`
 * generates (same package/path). The default is an empty
 * `class MainActivity: FlutterActivity()`; everything Flutter needs is still
 * here — we only add configureFlutterEngine to wire one channel.
 *
 * hc1: the base is FlutterFragmentActivity (an androidx FragmentActivity /
 * ComponentActivity). The `health` plugin casts the activity to
 * ComponentActivity to registerForActivityResult (Health Connect permission
 * screen), so on a plain FlutterActivity it failed to attach ("Error
 * registering plugin health"); local_auth likewise answered every
 * authenticate() with "no_fragment_activity".
 * Every override below exists on FlutterFragmentActivity with the same
 * signature; see .phaseB/proposals/hc1.md.
 *
 * Channel: "com.assisto/device_admin"
 *   isAdminActive()            -> Bool
 *   requestAdmin()             -> Bool (launches the system consent screen)
 *   lockNow()                  -> Bool (requires active admin)
 *   startAlarm()               -> Bool (loud alarm-stream sound + vibrate)
 *   stopAlarm()                -> Bool
 *   openAdminSettings()        -> Bool (so the user can DEACTIVATE/uninstall)
 *   adLaunchSuppressed()       -> Bool (admob: last launch/resume was NOT the
 *                                 plain launcher icon; read once, then cleared)
 *
 * Every call that needs admin re-checks isAdminActive() so Dart can never fake
 * a protection that the OS hasn't actually granted.
 */
class MainActivity : FlutterFragmentActivity() {

    private val channelName = "com.assisto/device_admin"
    private var alarmPlayer: MediaPlayer? = null

    private val adminComponent: ComponentName
        get() = ComponentName(this, AssistoDeviceAdminReceiver::class.java)

    private val dpm: DevicePolicyManager
        get() = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager

    // ---- lock screen: ONLY a ringing call may show Assisto on a locked phone.
    // Nothing in the manifest makes the app visible over the keyguard; the
    // permission is granted per launch, when the full-screen intent of a call
    // notification (flutter_local_notifications puts our payload JSON in the
    // "payload" extra) starts or re-enters this activity, and is taken back
    // when the call screen closes (Dart "release") or the app leaves the
    // screen (onStop). fcsos: a family SOS alarm launch shows over the lock
    // screen the same way (its alarm page only; released when it closes).
    // calls-a: a re-created activity (savedInstanceState) must never answer
    // the original call intent a second time.
    private var restored = false

    override fun onCreate(savedInstanceState: Bundle?) {
        restored = savedInstanceState != null
        // calls-a: a call launch shows over the lock screen from the very
        // first window frame (not after the engine started).
        try {
            if (!restored && (com.assisto.assisto.calls.CallLaunch.parse(intent) != null ||
                    careCallPayload(intent) != null || sosPayload(intent) != null || isDestAlarmLaunch(intent))) {
                setOverLockScreen(true)
            }
        } catch (e: Throwable) {
        }
        super.onCreate(savedInstanceState)
        markAdLaunchSource(intent)
        applyLockScreenPolicy(intent)
        applyVoiceLaunch(intent)
    }

    // calls-a: COLD start from a call's Accept / tap / full-screen intent ->
    // the first Flutter route IS the call (or ringing) screen, decided from
    // the intent before any Dart runs (no method-channel call before the
    // first frame). Anything else: Flutter's default (the "route" extra /
    // manifest meta-data; null -> deep link / "/").
    override fun getInitialRoute(): String? {
        if (!restored) {
            try {
                val r = com.assisto.assisto.calls.CallLaunch.initialRoute(intent)
                if (r != null) return r
            } catch (e: Throwable) {
            }
            // carecall: a Care Call ring's tap / full-screen launch -> the ring
            // screen is the first route (Dart CareCallRingScreen.onGenerateRoute)
            try {
                val raw = careCallPayload(intent)
                if (raw != null && intent?.getStringExtra("actionId").isNullOrEmpty()) {
                    return "/carecall_ring?p=" + java.net.URLEncoder.encode(raw, "UTF-8")
                }
            } catch (e: Throwable) {
            }
            // fcsos: an SOS alarm's full-screen / tap launch -> the alarm page
            try {
                val raw = sosPayload(intent)
                if (raw != null && intent?.getStringExtra("actionId").isNullOrEmpty()) {
                    return "/sos_alarm?p=" + java.net.URLEncoder.encode(raw, "UTF-8")
                }
            } catch (e: Throwable) {
            }
        }
        return try {
            super.getInitialRoute()
        } catch (e: Throwable) {
            null
        }
    }

    override fun onNewIntent(intent: Intent) {
        // halaladz: assisto://link-halaladz?code=X has no path and Flutter's
        // WARM route keeps only path + query ("/?code=X") — give it the path
        // /link-halaladz first so Dart sees "/link-halaladz?code=X".
        try {
            val d = intent.data
            if (d != null && d.scheme == "assisto" && d.host == "link-halaladz" &&
                d.path.isNullOrEmpty()) {
                intent.data = d.buildUpon().path("/link-halaladz").build()
            }
        } catch (e: Throwable) {
        }
        super.onNewIntent(intent)
        setIntent(intent)
        markAdLaunchSource(intent)
        applyLockScreenPolicy(intent)
        applyVoiceLaunch(intent)
        // calls-a: WARM start (Assisto in the background / on the lock
        // screen): hand the call launch to Dart directly, at once.
        try {
            com.assisto.assisto.calls.CallLaunch.deliverWarm(intent)
        } catch (e: Throwable) {
        }
        // callpip: "Return to call" on the ongoing-call notification.
        try {
            com.assisto.assisto.calls.CallsChannel.onIntent(intent)
        } catch (e: Throwable) {
        }
        // c3-msg: conversation shortcut tapped while Assisto is running.
        try {
            com.assisto.assisto.messaging.C3MessagingChannel.onNewIntent(intent)
        } catch (e: Throwable) {
        }
    }

    // c3-msg + c2-calls: results of the phone's sound pickers. Each channel
    // answers true only for its own request code (0xC3 / 0x5a11); everything
    // else goes to super, which on ComponentActivity first dispatches
    // ActivityResultRegistry results (the health plugin's Health Connect
    // permission launcher) and then forwards to plugins via FlutterFragment.
    @Deprecated("Legacy result path kept for the startActivityForResult pickers")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        try {
            if (com.assisto.assisto.messaging.C3MessagingChannel
                    .onActivityResult(this, requestCode, resultCode, data)) return
        } catch (e: Throwable) {
        }
        // c2-calls: the ringtone picker result (request code 0x5a11 only).
        try {
            if (com.assisto.assisto.calls.CallsChannel
                    .onActivityResult(requestCode, resultCode, data)) return
        } catch (e: Throwable) {
        }
        @Suppress("DEPRECATION")
        super.onActivityResult(requestCode, resultCode, data)
    }

    // Part 3 (a3-voice): an assist / wake launch marks "open Assisto Voice"
    // and, on a locked phone, lets THAT launch show over the keyguard (the
    // voice screen asks to unlock before anything private and releases the
    // lock screen as it closes; onStop releases it too). Runs AFTER the call
    // policy, which clears the flag for every non-call launch.
    private fun applyVoiceLaunch(i: Intent?) {
        try {
            com.assisto.assisto.voice.AssistoVoiceChannel.applyLaunchIntent(this, i)
        } catch (e: Throwable) {
        }
    }

    // ---- admob (owner 25 Oct): NO app-open ad when Assisto was opened by
    // anything but the plain launcher icon — a notification / SOS / safety
    // alert / call (full-screen intent "payload"), an alarm or reminder
    // notification, the home-screen widget ("assisto_src"), a deep link
    // (data URI), a foreground-service button, an assist/voice launch. Dart
    // reads (and clears) the flag through "adLaunchSuppressed" right before
    // it would show an app-open ad. Plain field, no I/O: never slows launch.
    private var adSuppress = false

    private fun markAdLaunchSource(i: Intent?) {
        try {
            if (i == null) return
            val plainLauncher = i.action == Intent.ACTION_MAIN &&
                (i.categories?.contains(Intent.CATEGORY_LAUNCHER) == true) &&
                i.data == null &&
                (i.extras == null || i.extras!!.isEmpty())
            if (!plainLauncher) adSuppress = true
        } catch (e: Throwable) {
            adSuppress = true
        }
    }

    override fun onStop() {
        setOverLockScreen(false)
        super.onStop()
    }

    // ring-everywhere: while Assisto is on screen a call push is NOT drawn
    // natively — the running app shows its in-app incoming screen instead.
    override fun onResume() {
        super.onResume()
        com.assisto.assisto.calls.IncomingCall.appInForeground = true
    }

    override fun onPause() {
        com.assisto.assisto.calls.IncomingCall.appInForeground = false
        super.onPause()
    }

    private fun applyLockScreenPolicy(i: Intent?) {
        // call-reply: the ring's Reply button -> declined natively; the chat
        // it opens never shows over the lock screen, never "answered".
        val replied = try {
            com.assisto.assisto.calls.IncomingCall.onReplyLaunch(this, i)
        } catch (e: Throwable) {
            false
        }
        if (replied) {
            setOverLockScreen(false)
            return
        }
        var callId = ""
        val isCall = try {
            val raw = i?.getStringExtra("payload")
            val js = if (raw != null) JSONObject(raw) else null
            callId = js?.optString("call_id") ?: ""
            js != null && js.optString("kind") == "call"
        } catch (e: Exception) {
            false
        }
        // carecall: a Care Call ring (tap / full-screen) also shows over the
        // lock screen for that one launch — the same per-launch rule as calls.
        val isCareCall = try {
            careCallPayload(i) != null
        } catch (e: Throwable) {
            false
        }
        // fcsos: an SOS alarm launch too (same per-launch rule)
        val isSos = try {
            sosPayload(i) != null
        } catch (e: Throwable) {
            false
        }
        // sjtrain: the destination alarm's full-screen ring — same per-launch rule
        setOverLockScreen(isCall || isCareCall || isSos || isDestAlarmLaunch(i))
        // calls-a: ONLY Accept takes over from the native ring (Telecom marked
        // answered + the ring notification cancelled on the tap). A tap /
        // full-screen launch just SHOWS the ringing screen: the native ring
        // (insistent notification sound + Telecom RINGING) keeps ringing until
        // Accept / Decline / timeout / call_cancel — before calls-a every call
        // launch ended the Telecom ring here, and over the lock screen that
        // left a silent ringing screen.
        if (isCall && callId.isNotEmpty() &&
            i?.getStringExtra("actionId") ==
            com.assisto.assisto.calls.IncomingCall.ACTION_ACCEPT &&
            ((i?.flags ?: 0) and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) {
            try {
                com.assisto.assisto.calls.TelecomBridge.answered(callId)
            } catch (e: Throwable) {
            }
            try {
                com.assisto.assisto.calls.CallLaunch.answeredHere(applicationContext, callId)
            } catch (e: Throwable) {
            }
        }
    }

    /** carecall: the notification payload JSON when this launch is a Care
     *  Call ring (kind "carecall"), else null. Never throws; Recents
     *  re-deliveries never count. */
    private fun careCallPayload(i: Intent?): String? {
        return try {
            if (i == null) return null
            if ((i.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return null
            val raw = i.getStringExtra("payload") ?: return null
            if (JSONObject(raw).optString("kind") == "carecall") raw else null
        } catch (e: Throwable) {
            null
        }
    }

    /** fcsos: the payload JSON when this launch is a family SOS / fall alarm
     *  (push kind "sos" with a delivery id), else null. Same per-launch rule
     *  as calls / Care Call: shown over the lock screen for that one launch,
     *  handed back when the alarm page closes (Dart LockScreenGuard). */
    private fun sosPayload(i: Intent?): String? {
        return try {
            if (i == null) return null
            if ((i.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return null
            val raw = i.getStringExtra("payload") ?: return null
            val js = JSONObject(raw)
            val ak = js.optString("alert_kind", "sos")
            if (js.optString("kind") == "sos" && js.optString("delivery_id").isNotEmpty() &&
                (ak == "sos" || ak == "fall")) raw else null
        } catch (e: Throwable) {
            null
        }
    }

    /** sjtrain: a destination-alarm ring launch (payload kind "dest_alarm").
     *  Never throws; Recents re-deliveries never count. */
    private fun isDestAlarmLaunch(i: Intent?): Boolean {
        return try {
            if (i == null) return false
            if ((i.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return false
            val raw = i.getStringExtra("payload") ?: return false
            JSONObject(raw).optString("kind") == "dest_alarm"
        } catch (e: Throwable) {
            false
        }
    }

    private fun setOverLockScreen(on: Boolean) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
                setShowWhenLocked(on)
                setTurnScreenOn(on)
            } else {
                @Suppress("DEPRECATION")
                val flags = WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or
                    WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
                if (on) window.addFlags(flags) else window.clearFlags(flags)
            }
        } catch (e: Exception) {
            // never crash the app over a window flag
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        // circle-screenshare: screen share in a My Circle video call
        // ("com.assisto/screenshare"). Handler only — the mediaProjection
        // foreground service starts ONLY after the user's consent.
        try {
            com.assisto.assisto.calls.ScreenShareChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // remote support (mockup 04): which app is in front while the helped
        // person shares her screen, so money / bank apps are blacked out
        // ("com.assisto/foreground_app", Usage access; NO Accessibility).
        try {
            com.assisto.assisto.calls.ForegroundAppChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // CCTV Part 4 Shop Box mode: keep-screen-on + charging state. Handler
        // registration only — nothing runs until Dart calls it (lazy).
        try {
            com.assisto.assisto.shopbox.ShopBoxChannel.register(flutterEngine, this)
        } catch (e: Throwable) {
        }
        // fcsos: SOS alarm through Do Not Disturb (only with the user's DND
        // access). Handler registration only — lazy.
        try {
            com.assisto.assisto.sos.SosDndChannel.register(flutterEngine, this)
        } catch (e: Throwable) {
        }
        // v1-vehicle: ELM327 OBD over classic Bluetooth. Registering is free;
        // the adapter is only touched when Dart calls it from the OBD screen.
        try {
            com.assisto.assisto.vehicle.ObdBtChannel.register(flutterEngine, this)
        } catch (e: Throwable) {
        }
        // flag-itag: Bluetooth iTag key finder ("com.assisto/itag"). Handler
        // only — the adapter is touched when the tag screen calls (lazy).
        try {
            com.assisto.assisto.itag.ItagChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // Part 3 (a3-voice): Assisto Voice channel "com.assisto/voice". Installs
        // a handler only — TTS / camera / wake word are created on first use.
        try {
            com.assisto.assisto.voice.AssistoVoiceChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // c3-msg: message sound picker, bubbles, conversation launch. Handler
        // only — nothing runs until Dart calls it.
        try {
            com.assisto.assisto.messaging.C3MessagingChannel.register(this, flutterEngine)
        } catch (e: Throwable) {
        }
        // c2-calls: "com.assisto/calls" (tones, ringtone + picker, proximity,
        // PiP). Handler only — nothing is created until Dart calls it.
        try {
            com.assisto.assisto.calls.CallsChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // audioroute: ONE app-wide audio route owner ("com.assisto/audio_route"):
        // Bluetooth / wired headsets for calls, voice notes and the assistant.
        // Handler only — AudioManager is touched on the first Dart call.
        try {
            com.assisto.assisto.audio.AudioRouteChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // ---- p2-photo ---- Photo Studio: ML Kit faces + ONNX Runtime upscaler
        // ("com.assisto/photo_native") and FLAG_SECURE for free previews
        // ("com.assisto/photo_secure"). Handlers only — ML Kit / ORT are created
        // on the first call from an open Photo Studio, never at launch.
        try {
            com.assisto.assisto.photo.PhotoNativeChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // ---- invite-join ---- Play Install Referrer ("com.assisto/install_referrer"):
        // handler only; the Play service is bound when Dart asks (once per install).
        try {
            com.assisto.assisto.growth.InstallReferrerChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // mock07: "Apply by email" with the CV PDF attached
        // ("com.assisto/email_apply"). Handler only — runs on a tap.
        try {
            com.assisto.assisto.career.EmailApplyChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // ---- tl1 ---- OEM background guide ("com.assisto/oem_guide"): device
        // + battery-state lookups and the vendor settings screens. Handler only
        // — nothing is resolved or started until the guide screen calls it.
        try {
            com.assisto.assisto.oem.OemGuideChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // ops-watch: previous-exit reasons ("com.assisto/exit_info") for our
        // own crash / ANR rate. Handler only — ApplicationExitInfo is read on
        // a background thread when Dart asks, ~20 s after start, never at launch.
        try {
            com.assisto.assisto.diag.ExitInfoChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // b6-antitheft: Lost/Stolen engine channel "com.assisto/antitheft".
        // Handler registration only — the foreground service starts lazily when
        // Dart calls start() after the user turns protection on (crash-guarded).
        try {
            com.assisto.assisto.antitheft.AntiTheftChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // fcbrain: family arrival watch ("com.assisto/family_watch"). Handler
        // only — the location service starts when Dart asks (user consent).
        try {
            com.assisto.assisto.family.FamilyWatchChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // journey100: Safe Journey battery % ("com.assisto/journey"). Handler
        // only — BatteryManager is read when Dart asks, never at launch.
        try {
            com.assisto.assisto.journey.JourneyChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // train: destination-alarm sound ("com.assisto/train_alarm"). Handler
        // only — MediaPlayer / TextToSpeech are made when an alarm fires.
        try {
            com.assisto.assisto.train.TrainAlarmChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // train-app: Train Tracker V2 ("com.assisto/train_v2") — serving cell
        // (opt-in, while sharing), battery, the share-to-Assisto target.
        // Handler only; nothing is read at launch.
        try {
            com.assisto.assisto.train.TrainV2Channel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // cashguard: Guard Box on-device person model ("com.assisto/guardbox").
        // Handler only — the ORT session is created on the first detect()
        // from an open Guard Box screen (flag guard_box_mode), never at launch.
        try {
            com.assisto.assisto.guardbox.GuardBoxChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // viewonce: "com.assisto/video_compress" (trim + 720p before send).
        // Handler only — the media3 Transformer is made when Dart asks.
        try {
            com.assisto.assisto.media.VideoCompressChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // callmoney: "com.assisto/notif_listen" (after-call note + money from
        // notifications). Handler only — the listener is bound by Android only
        // after the user grants Notification access; nothing runs at launch.
        try {
            com.assisto.assisto.notiflisten.NotifListenChannel.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        // fcelder: Silent Watch ("com.assisto/silent_watch"). Handler only —
        // alarms exist only after an elder opted in on the consent screen.
        try {
            com.assisto.assisto.silentwatch.SilentWatch.register(
                this, flutterEngine.dartExecutor.binaryMessenger
            )
        } catch (e: Throwable) {
        }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "com.assisto/lockscreen")
            .setMethodCallHandler { call, result ->
                if (call.method == "release") {
                    setOverLockScreen(false)
                    result.success(null)
                } else {
                    result.notImplemented()
                }
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "isAdminActive" -> result.success(dpm.isAdminActive(adminComponent))

                    "requestAdmin" -> {
                        if (dpm.isAdminActive(adminComponent)) {
                            result.success(true)
                        } else {
                            val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN)
                                .putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, adminComponent)
                                .putExtra(
                                    DevicePolicyManager.EXTRA_ADD_EXPLANATION,
                                    call.argument<String>("explanation")
                                        ?: "Assisto needs device-admin to lock your phone " +
                                        "if it is lost or stolen."
                                )
                            startActivity(intent)
                            // The user's choice lands on the system screen; Dart
                            // re-polls isAdminActive() on resume (honest state).
                            result.success(false)
                        }
                    }

                    "lockNow" -> {
                        if (!dpm.isAdminActive(adminComponent)) {
                            result.success(false)
                        } else {
                            try {
                                dpm.lockNow()
                                result.success(true)
                            } catch (e: SecurityException) {
                                result.success(false)
                            }
                        }
                    }

                    "startAlarm" -> result.success(startAlarm())
                    "stopAlarm" -> result.success(stopAlarm())

                    // Device model + Android version for the Settings → About
                    // long-press "copy for bug report". Reuses this channel so we
                    // add NO new native plugin (keeps the launch path minimal).
                    "deviceInfo" -> result.success(
                        mapOf(
                            "model" to "${Build.MANUFACTURER} ${Build.MODEL}",
                            "androidRelease" to Build.VERSION.RELEASE,
                            "sdkInt" to Build.VERSION.SDK_INT
                        )
                    )

                    // nearby: the country the phone is in (mobile network)
                    // and the SIM's home country, for the emergency numbers.
                    // No permission needed; any failure -> empty strings.
                    "phoneCountry" -> {
                        var net = ""
                        var sim = ""
                        try {
                            val tm = getSystemService(android.content.Context.TELEPHONY_SERVICE)
                                as? android.telephony.TelephonyManager
                            net = tm?.networkCountryIso ?: ""
                            sim = tm?.simCountryIso ?: ""
                        } catch (e: Throwable) {
                        }
                        result.success(mapOf("network" to net, "sim" to sim))
                    }

                    // tl2: Google's UMP / AdMob hashed test-device id (MD5 of
                    // ANDROID_ID, upper-case hex). Dart asks only while the
                    // owner's EEA-consent testing switch is on; the server
                    // then allows EEA debug for a LISTED test device only.
                    "umpDeviceHash" -> {
                        var h = ""
                        try {
                            val id = android.provider.Settings.Secure.getString(
                                contentResolver, android.provider.Settings.Secure.ANDROID_ID) ?: ""
                            if (id.isNotEmpty()) {
                                val md = java.security.MessageDigest.getInstance("MD5")
                                h = md.digest(id.toByteArray()).joinToString("") { "%02X".format(it) }
                            }
                        } catch (e: Throwable) {
                        }
                        result.success(h)
                    }

                    // CI launch-safety probe: returns the "ao_open" intent extra
                    // (a ChatNav route name) so the emulator smoke test can open
                    // one feature screen and exercise its real native plugins.
                    // Null for normal launches — Dart only reads it in debug.
                    "aoSmokeOpen" -> result.success(intent?.getStringExtra("ao_open"))

                    // admob: was this launch / resume from a notification,
                    // call, alarm, widget, deep link...? Read once, then cleared.
                    "adLaunchSuppressed" -> {
                        val v = adSuppress
                        adSuppress = false
                        result.success(v)
                    }

                    // play-fgs: a foreground-service notification button asked
                    // to open one screen (allow-listed in Dart). Read once.
                    "notifOpen" -> {
                        val v = intent?.getStringExtra("assisto_open")
                        intent?.removeExtra("assisto_open")
                        result.success(v)
                    }

                    "openAdminSettings" -> {
                        try {
                            startActivity(
                                Intent(Settings.ACTION_SECURITY_SETTINGS)
                                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            )
                            result.success(true)
                        } catch (e: Exception) {
                            result.success(false)
                        }
                    }

                    else -> result.notImplemented()
                }
            }
    }

    private fun startAlarm(): Boolean {
        return try {
            stopAlarm()
            val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            am.setStreamVolume(
                AudioManager.STREAM_ALARM,
                am.getStreamMaxVolume(AudioManager.STREAM_ALARM),
                0
            )
            var uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
            if (uri == null) return false
            alarmPlayer = MediaPlayer().apply {
                setDataSource(applicationContext, uri)
                setAudioStreamType(AudioManager.STREAM_ALARM)
                isLooping = true
                prepare()
                start()
            }
            vibrateLoop()
            true
        } catch (e: Exception) {
            false
        }
    }

    private fun stopAlarm(): Boolean {
        return try {
            alarmPlayer?.let {
                if (it.isPlaying) it.stop()
                it.release()
            }
            alarmPlayer = null
            true
        } catch (e: Exception) {
            alarmPlayer = null
            true
        }
    }

    private fun vibrateLoop() {
        val vibrator: Vibrator? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val vm = getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager
            vm?.defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
        }
        val pattern = longArrayOf(0, 600, 400)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            vibrator?.vibrate(VibrationEffect.createWaveform(pattern, 0))
        } else {
            @Suppress("DEPRECATION")
            vibrator?.vibrate(pattern, 0)
        }
    }

    // calls-a: Home / Recents during a live VIDEO call (API 26-30) -> system
    // picture-in-picture; API 31+ auto-enters via setAutoEnterEnabled.
    override fun onUserLeaveHint() {
        super.onUserLeaveHint()
        try {
            com.assisto.assisto.calls.CallsChannel.onUserLeaveHint()
        } catch (e: Throwable) {
        }
    }

    // c2-calls: PiP mode changes go to the calls channel (crash-guarded).
    override fun onPictureInPictureModeChanged(
        isInPictureInPictureMode: Boolean,
        newConfig: android.content.res.Configuration
    ) {
        super.onPictureInPictureModeChanged(isInPictureInPictureMode, newConfig)
        try {
            com.assisto.assisto.calls.CallsChannel.onPipChanged(isInPictureInPictureMode)
        } catch (e: Throwable) {
        }
    }

    override fun onDestroy() {
        try {
            com.assisto.assisto.calls.CallsChannel.release()
        } catch (e: Throwable) {
        }
        stopAlarm()
        super.onDestroy()
    }
}
