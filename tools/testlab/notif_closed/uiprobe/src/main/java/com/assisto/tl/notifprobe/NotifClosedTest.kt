package com.assisto.tl.notifprobe

import android.content.Intent
import android.os.SystemClock
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.BySelector
import androidx.test.uiautomator.Direction
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.UiObject2
import androidx.test.uiautomator.Until
import java.net.HttpURLConnection
import java.net.URL
import java.time.Instant
import java.util.regex.Pattern
import org.json.JSONObject
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * tl2 notif-closed-real: closed-app notifications on a REAL phone (Test Lab;
 * OPPO ColorOS OP4F39L1 and Xiaomi HyperOS houji), driven from OUTSIDE the
 * app with UiAutomator (this APK instruments itself, so force-stopping the
 * app never kills the test).
 *
 * Mirrors the emulator proof (.github/workflows/notif-closed.yml,
 * tools/notifproof/np_driver.py case np2_reminder_closed): a reminder of
 * test account A falls due while the app is closed and the server's
 * push_due_reminders job sends the FCM "reminder" push. On a real phone
 * there is no adb root and no mock FCM, so the trigger is the LIVE server's
 * own reminder job (the same CI-side API the emulator driver calls:
 * POST /reminders/ with due_at), and Google's real FCM carries the push.
 *
 *  R1 "home"   reminder created while the app is OPEN (it may also schedule
 *              its own local alarm), then Home + `am kill` (process gone,
 *              not force-stopped) -> the title must be POSTED and seen in
 *              the notification shade.
 *  R2 "push"   reminder created AFTER the app was closed (the app cannot
 *              know it: only the server push can show it) -> same check.
 *  R3 "force"  `am force-stop` (what some OEM "swipe away" does), then a
 *              new reminder -> recorded only (INFO): Android delivers no
 *              push and no alarm to a force-stopped app, by design. The
 *              verdict never depends on R3.
 *
 * Evidence: logcat lines "TL_NOTIF {json}" (one per check + a final
 * TL_NOTIF_RESULT), parsed by tools/testlab/special_sets.py.
 * Credentials: instrumentation args tl_phone / tl_password (gcloud
 * --environment-variables, from the CALL_PROOF_A_* secrets); never logged.
 * Every reminder created here is deleted at the end.
 */
@RunWith(AndroidJUnit4::class)
class NotifClosedTest {
    private val inst = InstrumentationRegistry.getInstrumentation()
    private val dev = UiDevice.getInstance(inst)
    private val args = InstrumentationRegistry.getArguments()
    private val pkg = "com.assisto.assisto"
    private val api = (args.getString("tl_api") ?: "https://api.lifeassisto.com/api/v1").trimEnd('/')
    private val phone = args.getString("tl_phone") ?: ""
    private val password = args.getString("tl_password") ?: ""
    private val runTag = (args.getString("tl_run") ?: "local").takeLast(8)
    private val devTag = android.os.Build.MODEL.replace(Regex("[^A-Za-z0-9]"), "").takeLast(6)
    private val created = mutableListOf<Long>()
    private var token = ""

    private fun log(kind: String, vararg kv: Pair<String, Any?>) {
        val o = JSONObject()
        o.put("kind", kind)
        o.put("device", android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL)
        o.put("sdk", android.os.Build.VERSION.SDK_INT)
        for ((k, v) in kv) o.put(k, v)
        Log.i("TL_NOTIF", o.toString())
    }

    private fun sh(cmd: String): String = try {
        dev.executeShellCommand(cmd)
    } catch (e: Exception) {
        "ERR " + e.javaClass.simpleName
    }

    private fun res(id: String): BySelector = By.res(Pattern.compile("(.*:id/)?" + Pattern.quote(id)))

    private fun find(sel: BySelector, ms: Long): UiObject2? = dev.wait(Until.findObject(sel), ms)

    // ------------------------------------------------------------------ API
    private fun http(method: String, path: String, body: JSONObject? = null): Pair<Int, JSONObject> {
        val c = URL(api + path).openConnection() as HttpURLConnection
        c.requestMethod = method
        c.connectTimeout = 20000
        c.readTimeout = 30000
        c.setRequestProperty("Accept", "application/json")
        c.setRequestProperty("User-Agent", "assisto-testlab-notif-closed")
        if (token.isNotEmpty()) c.setRequestProperty("Authorization", "Token $token")
        if (body != null) {
            c.doOutput = true
            c.setRequestProperty("Content-Type", "application/json")
            c.outputStream.use { it.write(body.toString().toByteArray()) }
        }
        val code = c.responseCode
        val txt = try {
            (if (code < 400) c.inputStream else c.errorStream)?.bufferedReader()?.readText() ?: ""
        } catch (e: Exception) {
            ""
        }
        c.disconnect()
        val j = try {
            if (txt.trim().startsWith("{")) JSONObject(txt) else JSONObject()
        } catch (e: Exception) {
            JSONObject()
        }
        return code to j
    }

    private fun apiLogin(): Boolean {
        val (code, j) = http("POST", "/auth/login",
            JSONObject().put("identifier", phone).put("password", password))
        token = j.optString("token", "")
        log("api_login", "ok" to (code == 200 && token.isNotEmpty()), "http" to code)
        return token.isNotEmpty()
    }

    /** A reminder of account A due in [inSec] s; returns its title ("" on error). */
    private fun makeReminder(label: String, inSec: Long): String {
        val title = "TL $label $runTag$devTag ${(SystemClock.uptimeMillis() / 1000) % 10000}"
        val due = Instant.now().plusSeconds(inSec).toString()
        var (code, j) = http("POST", "/reminders/", JSONObject().put("title", title).put("due_at", due))
        if (code == 404) {
            val r = http("POST", "/reminders", JSONObject().put("title", title).put("due_at", due))
            code = r.first; j = r.second
        }
        val id = j.optLong("id", 0)
        if (id > 0) created.add(id)
        log("reminder_created", "case" to label, "ok" to (code in 200..201 && id > 0),
            "http" to code, "due_in_s" to inSec)
        return if (code in 200..201) title else ""
    }

    // ------------------------------------------------------------------- UI
    private fun launchApp() {
        val ctx = inst.context
        val i = ctx.packageManager.getLaunchIntentForPackage(pkg)
            ?: throw AssertionError("Assisto is not installed")
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
        ctx.startActivity(i)
        dev.wait(Until.hasObject(By.pkg(pkg).depth(0)), 30000)
    }

    private fun clickIf(sel: BySelector, ms: Long = 1500): Boolean {
        val o = find(sel, ms) ?: return false
        return try {
            o.click(); SystemClock.sleep(1200); true
        } catch (e: Exception) {
            false
        }
    }

    private val homeSel: BySelector =
        By.desc(Pattern.compile("^(Open menu|মেনু খুলুন|Open navigation menu)$"))

    /** Language -> login (if needed) -> every first-run prompt dismissed by
     *  its RoboId (tl2), Google's consent form by its label -> home. */
    private fun signInToHome(): Boolean {
        launchApp()
        clickIf(res("tl_lang_en"), 20000)
        clickIf(res("tl_lang_continue"), 3000)
        val id = find(res("tl_login_id"), 20000)
        if (id != null) {
            id.click(); SystemClock.sleep(600)
            find(res("tl_login_id"), 3000)?.text = phone
            find(res("tl_login_password"), 3000)?.let {
                it.click(); SystemClock.sleep(600)
                find(res("tl_login_password"), 3000)?.text = password
            }
            dev.pressBack() // keyboard down
            clickIf(res("tl_login_submit"), 5000)
        }
        val dismiss = listOf(
            res("tl_onb_skip"), res("tl_ring_later"), res("tl_oem_later"), res("tl_bbl_later"),
            res("tl_fsi_later"), res("tl_update_later"), res("tl_mc_update_later"),
            By.text(Pattern.compile("^(Do not consent|Reject all)$")),
            By.res(Pattern.compile(".*permission_allow_button")),
            // label fallback for APKs before the tl2 RoboIds
            By.desc(Pattern.compile("^(Later|পরে|পরে করব|Not now|এখন না)$")),
        )
        val end = SystemClock.uptimeMillis() + 150_000
        while (SystemClock.uptimeMillis() < end) {
            if (dev.hasObject(homeSel) && dismiss.none { dev.hasObject(it) }) {
                log("home", "ok" to true)
                return true
            }
            var hit = false
            for (s in dismiss) if (clickIf(s, 300)) { hit = true; break }
            if (!hit) {
                // the ring checklist's Later is below the fold of a lazy list
                dev.findObject(By.scrollable(true))?.let {
                    try { it.scroll(Direction.DOWN, 1.0f) } catch (e: Exception) {}
                }
                SystemClock.sleep(1500)
            }
        }
        log("home", "ok" to false)
        return false
    }

    private fun pidOf(): String = sh("pidof $pkg").trim()

    /** Shade check for [title] until [untilMs] (uptime). posted = the system
     *  holds the notification (dumpsys); shade = UiAutomator saw the text. */
    private fun waitNotif(label: String, title: String, untilMs: Long, verdict: Boolean): Boolean {
        var posted = false
        var shade = false
        while (SystemClock.uptimeMillis() < untilMs && !(posted && shade)) {
            if (!posted) posted = sh("dumpsys notification --noredact").contains(title)
            if (!shade) {
                dev.openNotification()
                shade = dev.wait(Until.hasObject(By.textContains(title)), 8000)
                dev.pressBack()
                SystemClock.sleep(500)
                dev.pressHome()
            }
            if (!(posted && shade)) SystemClock.sleep(10000)
        }
        val ok = posted || shade
        log("check", "case" to label, "posted" to posted, "shade" to shade,
            "ok" to ok, "counts" to verdict)
        return ok
    }

    @Test
    fun closedAppNotifications() {
        assertTrue("tl_phone / tl_password instrumentation args missing",
            phone.isNotEmpty() && password.isNotEmpty())
        dev.wakeUp()
        sh("wm dismiss-keyguard")
        sh("pm grant $pkg android.permission.POST_NOTIFICATIONS")
        sh("appops set $pkg SCHEDULE_EXACT_ALARM allow")
        log("start", "run" to runTag)
        var r1 = false
        var r2 = false
        try {
            val home = signInToHome()
            assertTrue("could not reach home (login / first-run prompts)", home)
            assertTrue("API login of test account A failed", apiLogin())

            // R1: created while the app is open; let it sync, then close it
            val t1 = makeReminder("R1", 150)
            SystemClock.sleep(20000)
            dev.pressHome()
            SystemClock.sleep(3000)
            sh("am kill $pkg")
            SystemClock.sleep(2000)
            log("closed", "how" to "home+am kill", "pid_after" to pidOf())
            // R2: created after the app is closed -> only the server push
            val t2 = makeReminder("R2", 120)
            val until = SystemClock.uptimeMillis() + 240_000
            r1 = t1.isNotEmpty() && waitNotif("R1_home", t1, until, true)
            r2 = t2.isNotEmpty() && waitNotif("R2_push", t2, until + 30_000, true)

            // R3 (INFO only): force-stopped -> Android blocks push + alarms
            launchApp()
            SystemClock.sleep(8000)
            dev.pressHome()
            sh("am force-stop $pkg")
            log("closed", "how" to "force-stop", "pid_after" to pidOf())
            val t3 = makeReminder("R3", 90)
            if (t3.isNotEmpty()) waitNotif("R3_force_stop", t3, SystemClock.uptimeMillis() + 180_000, false)
        } finally {
            for (id in created) {
                try { http("DELETE", "/reminders/$id/") } catch (e: Exception) {}
            }
            log("cleanup", "deleted" to created.size)
            Log.i("TL_NOTIF_RESULT", JSONObject().put("R1_home", r1).put("R2_push", r2)
                .put("device", android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL).toString())
        }
        assertTrue("R1 (reminder, app closed by Home + kill) not shown", r1)
        assertTrue("R2 (server push after the app was closed) not shown", r2)
    }
}
