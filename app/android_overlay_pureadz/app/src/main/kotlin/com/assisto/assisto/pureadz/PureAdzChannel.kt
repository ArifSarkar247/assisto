package com.assisto.assisto.pureadz

import android.app.Activity
import android.content.Context
import android.view.View
import com.pureadz.sdk.AdLoadCallback
import com.pureadz.sdk.FullScreenContentCallback
import com.pureadz.sdk.PureAdz
import com.pureadz.sdk.PureAdzAdSize
import com.pureadz.sdk.PureAdzBannerView
import com.pureadz.sdk.PureAdzError
import com.pureadz.sdk.PureAdzInterstitialAd
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import io.flutter.plugin.common.StandardMessageCodec
import io.flutter.plugin.platform.PlatformView
import io.flutter.plugin.platform.PlatformViewFactory

/**
 * pureadz: Dart <-> PureAdz for the test screen (lib/ads/pureadz_test.dart).
 *   channel "com.assisto/pureadz": isTestMode, preloadInterstitial,
 *     showInterstitial (true when an ad was shown; returns after it closes)
 *   platform view "com.assisto/pureadz_banner": one adaptive 320x50 banner
 */
object PureAdzChannel {
    private var interstitial: PureAdzInterstitialAd? = null

    @JvmStatic
    fun register(engine: FlutterEngine, activity: Activity) {
        engine.platformViewsController.registry.registerViewFactory(
            "com.assisto/pureadz_banner", BannerFactory(activity))
        MethodChannel(engine.dartExecutor.binaryMessenger, "com.assisto/pureadz")
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "isTestMode" -> result.success(PureAdz.isTestMode())
                    "preloadInterstitial" -> { preload(activity); result.success(true) }
                    "showInterstitial" -> show(activity, result)
                    else -> result.notImplemented()
                }
            }
    }

    private fun preload(activity: Activity) {
        if (interstitial != null) return
        PureAdz.setInterstitialMinInterval(AdKeys.INTERSTITIAL, 120)   // at most one every 2 minutes
        PureAdzInterstitialAd.load(activity, AdKeys.INTERSTITIAL,
            object : AdLoadCallback<PureAdzInterstitialAd> {
                override fun onAdLoaded(ad: PureAdzInterstitialAd) { interstitial = ad }
                override fun onAdFailedToLoad(error: PureAdzError) { interstitial = null }
            })
    }

    // Never blocks the user: no ad loaded -> false at once.
    private fun show(activity: Activity, result: MethodChannel.Result) {
        val ad = interstitial ?: return result.success(false)
        interstitial = null
        ad.fullScreenContentCallback = object : FullScreenContentCallback {
            override fun onAdDismissed() { result.success(true); preload(activity) }
            override fun onAdFailedToShow(error: PureAdzError) { result.success(false); preload(activity) }
        }
        ad.show(activity)
    }

    private class BannerFactory(private val activity: Activity) :
        PlatformViewFactory(StandardMessageCodec.INSTANCE) {
        override fun create(context: Context, viewId: Int, args: Any?): PlatformView {
            val dm = activity.resources.displayMetrics
            val widthDp = (dm.widthPixels / dm.density).toInt()
            val banner = PureAdzBannerView(activity).apply {
                placementKey = AdKeys.BANNER
                setAdSize(PureAdzAdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(activity, widthDp))
                loadAd()
            }
            return object : PlatformView {
                override fun getView(): View = banner
                override fun dispose() = banner.destroy()
            }
        }
    }
}
