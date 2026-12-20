plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Sample APK of the v7 HTML prototype in a WebView, so testers see the latest design on a phone.
android {
    namespace = "com.getaway.prototype"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.getaway.prototype"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "v7-sample"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    // Served straight from the design folder, so the APK always matches the committed prototype.
    sourceSets["main"].assets.srcDirs("../../design/prototype/ocean")
}

dependencies {
    implementation("androidx.webkit:webkit:1.12.1")
}
