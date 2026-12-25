package com.assisto.assisto.voice

import android.content.Context
import java.util.Random
import java.util.concurrent.ConcurrentLinkedQueue

/**
 * mock-02 — TEST-ONLY audio for the emulator E2E (debuggable builds only,
 * same rule as AntiTheftService's hooks). The CI emulator has no voice, so
 * the e2e flow (integration_test/flows/wake_ads_proof_flow.dart, wk3) turns
 * this on and hands over synthetic 16 kHz PCM clips (tools/wakeword/proof/
 * make_clips.py: eSpeak voices, no real person). While it is on, the REAL
 * wake service feeds these clips — and quiet noise between them — to the
 * REAL engine + detector in 80 ms steps INSTEAD of the microphone; every
 * detection then runs the exact same path as a spoken one. A release build
 * is never debuggable: every call refuses and changes nothing.
 */
object WakeDebugFeed {
    @Volatile var on = false
    private val queue = ConcurrentLinkedQueue<ShortArray>()
    private val rnd = Random(2026)

    fun isDebuggable(ctx: Context): Boolean = try {
        (ctx.applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0
    } catch (e: Throwable) { false }

    fun arm(ctx: Context, enable: Boolean): String {
        if (!isDebuggable(ctx)) return "refused:not_debuggable"
        on = enable
        if (!enable) queue.clear()
        return "ok"
    }

    /** [pcm] = 16 kHz mono int16 little-endian. */
    fun replay(ctx: Context, pcm: ByteArray): String {
        if (!isDebuggable(ctx)) return "refused:not_debuggable"
        if (!on) return "refused:off"
        val total = pcm.size / 2
        var i = 0
        var chunks = 0
        while (i < total) {
            val n = minOf(OwwEngine.HOP, total - i)
            val c = ShortArray(OwwEngine.HOP)
            for (k in 0 until n) {
                val lo = pcm[2 * (i + k)].toInt() and 0xff
                val hi = pcm[2 * (i + k) + 1].toInt()
                c[k] = ((hi shl 8) or lo).toShort()
            }
            queue.add(c)
            i += n
            chunks++
        }
        return "queued:$chunks"
    }

    fun pending(): Int = queue.size

    /** The next 80 ms: a queued clip chunk, else quiet noise (a room). */
    fun next(): ShortArray {
        queue.poll()?.let { return it }
        val c = ShortArray(OwwEngine.HOP)
        for (k in c.indices) c[k] = (rnd.nextGaussian() * 40.0).toInt().toShort()
        return c
    }
}
