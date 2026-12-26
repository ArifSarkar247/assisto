// tl2 notif-closed-real: a STANDALONE self-instrumenting UiAutomator test APK
// (like androidx macrobenchmark). It is not part of the Flutter app: it drives
// the installed Assisto APK from outside, so it survives "am force-stop" of
// the app (an instrumentation inside the app's own process would die with it).
// Built only by .github/workflows/testlab.yml (device_set notif-closed-real).
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "assisto-notif-closed-probe"
include(":target", ":uiprobe")
