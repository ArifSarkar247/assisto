package com.assisto.assisto.voice

import android.content.Context
import android.os.SystemClock
import org.json.JSONArray
import org.json.JSONObject
import java.util.Calendar

/**
 * mock-02 (board rows 19/20) — what the phone remembers about "Hey Assisto",
 * ON THE PHONE ONLY (the wake service's private SharedPreferences):
 *
 *  * the wake history: one entry per real detection = its time, nothing
 *    else (no audio, no score, no text — what the user then said is kept by
 *    the Dart side next to it). Entries older than 7 days are dropped on
 *    every read and write; at most [MAX] entries.
 *  * the self-test counter: detections while the "Test the wake word" page
 *    is open are counted ([detections]) but never logged and never open
 *    Assisto Voice.
 *  * the local threshold nudge ([bias]): "I didn't say it" raises the
 *    detector's threshold a little on this phone only (capped), "Yes, me"
 *    lowers it again. Nothing is uploaded and the model is not changed.
 *  * listening time today (for the honest battery ESTIMATE on the history
 *    page).
 */
object WakeLog {
    const val KEEP_MS = 7L * 24 * 3600_000L
    const val MAX = 300
    const val MAX_BIAS = 0.03f

    /** Real detections since the app process started (self-test included). */
    @Volatile var detections = 0L
    @Volatile var lastWakeAt = 0L
    /** Bumped when [setBias] changes the nudge: the audio loop re-reads it. */
    @Volatile var biasVersion = 0
    /** elapsedRealtime until which detections are self-test detections. */
    @Volatile var selfTestUntil = 0L

    fun selfTestActive(): Boolean = SystemClock.elapsedRealtime() < selfTestUntil

    /** Arm the self-test for [seconds] (re-armed every try); 0 = off. */
    fun selfTest(seconds: Int) {
        selfTestUntil = if (seconds <= 0) 0L
        else SystemClock.elapsedRealtime() + seconds.coerceAtMost(120) * 1000L
    }

    @Synchronized
    fun detected(ctx: Context, test: Boolean) {
        val now = System.currentTimeMillis()
        detections++
        lastWakeAt = now
        if (test) return
        try {
            val keep = pruned(ctx, now)
            keep.put(JSONObject().put("id", now).put("t", now))
            while (keep.length() > MAX) keep.remove(0)
            WakeWordService.prefs(ctx).edit().putString("log", keep.toString()).apply()
        } catch (ignored: Throwable) {}
    }

    /** [{id, t}] oldest first, at most 7 days old. */
    @Synchronized
    fun list(ctx: Context): List<Map<String, Any>> {
        return try {
            val a = pruned(ctx, System.currentTimeMillis())
            WakeWordService.prefs(ctx).edit().putString("log", a.toString()).apply()
            (0 until a.length()).map {
                val o = a.getJSONObject(it)
                mapOf<String, Any>("id" to o.getLong("id"), "t" to o.getLong("t"))
            }
        } catch (e: Throwable) {
            emptyList()
        }
    }

    @Synchronized
    fun clear(ctx: Context) {
        try {
            WakeWordService.prefs(ctx).edit()
                .remove("log").remove("listen_day").remove("listen_ms").apply()
        } catch (ignored: Throwable) {}
    }

    private fun pruned(ctx: Context, now: Long): JSONArray {
        val raw = WakeWordService.prefs(ctx).getString("log", "[]") ?: "[]"
        val a = try { JSONArray(raw) } catch (e: Throwable) { JSONArray() }
        val out = JSONArray()
        for (i in 0 until a.length()) {
            val o = a.optJSONObject(i) ?: continue
            val t = o.optLong("t", 0L)
            if (t > 0 && now - t < KEEP_MS && t <= now + 60_000L) out.put(o)
        }
        return out
    }

    fun bias(ctx: Context): Float = try {
        WakeWordService.prefs(ctx).getFloat("bias", 0f).coerceIn(0f, MAX_BIAS)
    } catch (e: Throwable) { 0f }

    fun setBias(ctx: Context, b: Double) {
        try {
            val v = b.toFloat().coerceIn(0f, MAX_BIAS)
            WakeWordService.prefs(ctx).edit().putFloat("bias", v).apply()
            biasVersion++
        } catch (ignored: Throwable) {}
    }

    /** The detector threshold on this phone: the model's + the nudge. */
    fun effectiveThreshold(base: Float, bias: Float): Float =
        (base + bias.coerceIn(0f, MAX_BIAS)).coerceAtMost(0.995f)

    private fun day(now: Long): Int {
        val c = Calendar.getInstance()
        c.timeInMillis = now
        return c.get(Calendar.YEAR) * 1000 + c.get(Calendar.DAY_OF_YEAR)
    }

    @Synchronized
    fun addListen(ctx: Context, ms: Long) {
        if (ms <= 0) return
        try {
            val p = WakeWordService.prefs(ctx)
            val today = day(System.currentTimeMillis())
            val base = if (p.getInt("listen_day", 0) == today) p.getLong("listen_ms", 0L) else 0L
            p.edit().putInt("listen_day", today).putLong("listen_ms", base + ms).apply()
        } catch (ignored: Throwable) {}
    }

    fun listenToday(ctx: Context): Long = try {
        val p = WakeWordService.prefs(ctx)
        if (p.getInt("listen_day", 0) == day(System.currentTimeMillis())) p.getLong("listen_ms", 0L) else 0L
    } catch (e: Throwable) { 0L }
}
