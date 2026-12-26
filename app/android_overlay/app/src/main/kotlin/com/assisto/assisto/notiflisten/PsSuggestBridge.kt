package com.assisto.assisto.notiflisten

import android.app.Notification
import android.content.Context
import android.os.Handler
import android.os.Looper
import android.service.notification.StatusBarNotification
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodChannel

/**
 * ps-suggest (REMAINING_WORK new-4; owner yes inbox 031, mockup 82) — PS
 * date/task suggestions from chat notifications the user allowed.
 *
 * Owner conditions: default OFF (the Dart side sends on=true only after the
 * consent page AND the server switch, which stays off until the Play
 * notification-access declaration is submitted); per-app choice; processing
 * ON THE PHONE ONLY; NOTHING is logged; the other person's message text is
 * NEVER stored — it is handed to the running Assisto (in memory) and dropped.
 * When Assisto is not running, the notification is simply ignored (no queue).
 * Same package / OTP / money / SOS / call blocks as AI replies (AiReplyAllow).
 */
object PsSuggestBridge {
    const val NAME = "com.assisto/ps_suggest"
    private var channel: MethodChannel? = null
    private val main = Handler(Looper.getMainLooper())

    fun on(ctx: Context): Boolean = try {
        val p = NotifListenCore.prefs(ctx)
        p.getBoolean("ps_on", false) && !p.getString("ps_consent", null).isNullOrEmpty()
    } catch (_: Throwable) {
        false
    }

    private fun apps(ctx: Context): Set<String> = try {
        NotifListenCore.prefs(ctx).getStringSet("ps_apps", emptySet()) ?: emptySet()
    } catch (_: Throwable) {
        emptySet()
    }

    /** Called from MainActivity's channel registration (engine alive). */
    fun attach(messenger: BinaryMessenger) {
        channel = MethodChannel(messenger, NAME)
    }

    fun detach() {
        channel = null
    }

    /** Settings from Dart: {on, consent, apps}. Off clears everything. */
    fun configure(ctx: Context, on: Boolean, consent: String, apps: List<String>) {
        val e = NotifListenCore.prefs(ctx).edit()
        if (!on || consent.isEmpty()) {
            e.remove("ps_on").remove("ps_consent").remove("ps_apps")
        } else {
            e.putBoolean("ps_on", true).putString("ps_consent", consent).putStringSet("ps_apps", apps.toSet())
        }
        e.apply()
    }

    fun onPosted(ctx: Context, sbn: StatusBarNotification) {
        if (!on(ctx)) return
        val ch = channel ?: return                       // Assisto not running: ignored, never queued
        val pkg = sbn.packageName ?: return
        val n: Notification = sbn.notification ?: return
        val slug = AiReplyAllow.chatSlug(pkg, ctx.packageName, n.channelId) ?: return
        if (slug !in apps(ctx)) return
        val ex = n.extras ?: return
        val sender = ex.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.take(60)
        val text = ex.getCharSequence(Notification.EXTRA_TEXT)?.toString()?.take(500) ?: return
        if (AiReplyAllow.blockedText(sender, text) != null) return
        val args = mapOf("package" to pkg, "channel" to n.channelId, "sender" to sender, "text" to text)
        main.post {
            try {
                ch.invokeMethod("psNotification", args)
            } catch (_: Throwable) {
            }
        }
    }
}
