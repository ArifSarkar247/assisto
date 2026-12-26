// Placeholder target required by the com.android.test plugin. Never installed:
// the probe is self-instrumenting and drives com.assisto.assisto instead.
plugins {
    id("com.android.application")
}
android {
    namespace = "com.assisto.tl.notiftarget"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.assisto.tl.notiftarget"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
