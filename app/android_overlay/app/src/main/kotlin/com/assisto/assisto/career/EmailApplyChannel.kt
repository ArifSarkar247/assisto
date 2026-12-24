package com.assisto.assisto.career

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.net.Uri
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel
import java.io.File

/**
 * mock07 (owner mockup 07_job_apply_cv, board rows 27/28): "Apply by email"
 * WITH the CV PDF attached. A `mailto:` link cannot carry a file, so the
 * application goes out through an ACTION_SEND intent: To / Subject / the
 * letter + the CV PDF (a content:// URI with a one-time read grant). Gmail
 * when it is installed, otherwise the phone's chooser limited to EMAIL apps.
 * The user presses Send in their own email app — Assisto never sends it.
 *
 * Channel "com.assisto/email_apply"
 *   info() -> {gmail: Boolean, email_apps: Int}
 *   send({to, subject, body, path}) -> "gmail" | "chooser" | "no_email_app"
 *                                      | "no_file" | "error"
 *
 * The PDF must sit in <cacheDir>/share_plus/ (Dart writes it there): that
 * folder is served by share_plus's own FileProvider
 * ("${applicationId}.flutter.share_provider", cache-path "share_plus/"), so
 * no new provider / manifest entry is needed. Handler only — nothing runs
 * until the user taps the button; every path answers exactly once.
 */
object EmailApplyChannel {
    private const val NAME = "com.assisto/email_apply"
    private const val GMAIL = "com.google.android.gm"
    private const val SHARE_DIR = "share_plus"

    fun register(activity: Activity, messenger: BinaryMessenger) {
        MethodChannel(messenger, NAME).setMethodCallHandler { call, result ->
            try {
                when (call.method) {
                    "info" -> result.success(
                        mapOf("gmail" to hasGmail(activity), "email_apps" to emailApps(activity))
                    )
                    "send" -> result.success(send(activity, call))
                    else -> result.notImplemented()
                }
            } catch (e: Throwable) {
                try { result.success("error") } catch (e2: Throwable) {}
            }
        }
    }

    private fun hasGmail(ctx: Context): Boolean = try {
        ctx.packageManager.getApplicationInfo(GMAIL, 0).enabled
    } catch (e: Throwable) {
        false
    }

    private fun emailApps(ctx: Context): Int = try {
        ctx.packageManager.queryIntentActivities(
            Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:")), 0
        ).size
    } catch (e: Throwable) {
        0
    }

    /** content:// URI of a file in <cacheDir>/share_plus/ through share_plus's
     *  FileProvider (reflection: androidx.core is only on the runtime path). */
    private fun uriFor(ctx: Context, f: File): Uri? {
        val authority = ctx.packageName + ".flutter.share_provider"
        try {
            val fp = Class.forName("androidx.core.content.FileProvider")
            val m = fp.getMethod("getUriForFile", Context::class.java, String::class.java, File::class.java)
            return m.invoke(null, ctx, authority, f) as Uri
        } catch (e: Throwable) {
        }
        // same shape FileProvider builds for <cache-path name="cache" path="share_plus/"/>
        return Uri.Builder().scheme("content").authority(authority)
            .encodedPath("/cache/" + Uri.encode(f.name)).build()
    }

    private fun send(activity: Activity, call: MethodCall): String {
        val to = call.argument<String>("to") ?: ""
        val subject = call.argument<String>("subject") ?: ""
        val body = call.argument<String>("body") ?: ""
        val path = call.argument<String>("path") ?: ""
        val f = File(path)
        val dir = File(activity.cacheDir, SHARE_DIR).canonicalFile
        if (!f.isFile || f.canonicalFile.parentFile != dir) return "no_file"
        val uri = uriFor(activity, f) ?: return "no_file"

        fun base(): Intent = Intent(Intent.ACTION_SEND).apply {
            type = "application/pdf"
            if (to.isNotEmpty()) putExtra(Intent.EXTRA_EMAIL, arrayOf(to))
            putExtra(Intent.EXTRA_SUBJECT, subject)
            putExtra(Intent.EXTRA_TEXT, body)
            putExtra(Intent.EXTRA_STREAM, uri)
            clipData = ClipData.newRawUri(f.name, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }

        if (hasGmail(activity)) {
            try {
                activity.startActivity(base().setPackage(GMAIL))
                return "gmail"
            } catch (e: ActivityNotFoundException) {
            } catch (e: SecurityException) {
            }
        }
        if (emailApps(activity) == 0) return "no_email_app"
        // email apps only: the chooser resolves through a mailto: selector,
        // the chosen app still gets the ACTION_SEND with the attachment
        val i = base().apply { selector = Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:")) }
        return try {
            activity.startActivity(
                Intent.createChooser(i, null).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            )
            "chooser"
        } catch (e: ActivityNotFoundException) {
            "no_email_app"
        }
    }
}
