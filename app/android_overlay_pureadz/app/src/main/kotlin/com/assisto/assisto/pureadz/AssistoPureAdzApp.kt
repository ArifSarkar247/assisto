package com.assisto.assisto.pureadz

import android.app.Application
import android.util.Log
import com.pureadz.sdk.PureAdz
import com.pureadz.sdk.core.ContentRating
import com.pureadz.sdk.core.RequestConfig

/**
 * pureadz (owner order 13 Dec, ASSISTO_ANDROID_STEPS.md step 4): PureAdz SDK
 * 0.4.0, TEST ADS ONLY. Copied into the "Assisto Test" (staging) build only —
 * never the Play build. No app-open ad (owner: one banner + one interstitial).
 */
class AssistoPureAdzApp : Application() {
    override fun onCreate() {
        super.onCreate()
        try {
            PureAdz.setDebugLogging(true)                   // logcat tag "PureAdz"
            PureAdz.initialize(this)                        // ad server https://ad.pureadz.com
            PureAdz.setRequestConfiguration(
                RequestConfig.Builder()
                    // OWNER RULE (Assisto = owner's app): test ads ONLY, in EVERY build. Never make this conditional.
                    .setForceTestMode(true)
                    .setChildDirected(false)
                    .setMaxAdContentRating(ContentRating.PG)
                    .build(),
            )
            Log.i("PureAdz", "Assisto: test mode=" + PureAdz.isTestMode())
        } catch (t: Throwable) {
            // an ad SDK must never stop Assisto from starting
            Log.w("PureAdz", "Assisto: init failed " + t.javaClass.simpleName)
        }
    }
}
