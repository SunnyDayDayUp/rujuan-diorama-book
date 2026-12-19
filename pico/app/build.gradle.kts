import groovy.json.JsonOutput
import groovy.json.JsonSlurper

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.compose.compiler)
}

android {
    namespace = "com.rujuan.reader"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.rujuan.reader"
        minSdk = 35
        targetSdk = 35
        versionCode = 3
        versionName = "1.2"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk { abiFilters.add("arm64-v8a") }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    buildFeatures {
        compose = true
    }
}

dependencies {
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation(libs.androidx.core.ktx)
    implementation(platform(libs.spatial.bom))
    implementation(libs.spatial.core)
    implementation(libs.spatial.ui.platform)
    implementation(libs.spatial.ui.foundation)
    implementation(libs.spatial.ui.design)
    implementation(libs.spatial.ui.sense)
    implementation(libs.spatial.ui.tracking)
    implementation(libs.androidx.ui.tooling)
    implementation(libs.androidx.annotation)
    implementation(libs.androidx.appcompat)
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    debugImplementation(libs.androidx.ui.tooling.preview)
}

configurations.all {
    resolutionStrategy {
        exclude("androidx.compose.ui", "ui")
        exclude("androidx.compose.ui", "ui-graphics")
        exclude("androidx.compose.ui", "ui-text")
        exclude("androidx.compose.foundation", "foundation")
    }
}

// Build the playable edition directly from the manuscript. Do not ship
// editorial notes, the asset history or the other prototype versions.
val readerAssets = layout.buildDirectory.dir("generated/readerAssets")
val manuscript = file("../../stories/sangetsuki-long/book.json")
val assetsById = (JsonSlurper().parse(manuscript, "UTF-8") as Map<*, *>)["assets"] as Map<*, *>
val hilltop = (assetsById["look-back-pano"] as Map<*, *>)["prototype"].toString()
require(hilltop.matches(Regex("media/[a-f0-9]{64}[.]glb")))
val syncBook by tasks.registering(Sync::class) {
    inputs.file(manuscript)
    from(manuscript.parentFile) {
        include("build/reader/*.glb", "build/look-back-v0.8.glb")
        into("sangetsuki-long")
    }
    from(manuscript.parentFile.resolve(hilltop)) {
        rename { "hilltop.glb" }
        into("sangetsuki-long")
    }
    into(readerAssets)
    doLast {
        val book = JsonSlurper().parse(manuscript, "UTF-8") as Map<*, *>
        val pages = (book["pages"] as List<*>).map { entry ->
            val page = entry as Map<*, *>
            val id = page["id"].toString()
            require(id.matches(Regex("[a-z0-9-]+")))
            val model = "sangetsuki-long/build/" + when (id) {
                "look-back" -> "look-back-v0.8.glb"
                else -> "reader/$id.glb"
            }
            check(destinationDir.resolve(model).isFile) { "Missing spread $model" }
            val spread = mutableMapOf("id" to id, "model" to model, "text" to page["text"])
            if (id == "look-back") {
                val panorama = "sangetsuki-long/hilltop.glb"
                check(destinationDir.resolve(panorama).isFile) { "Missing panorama" }
                spread["panorama"] = panorama
            }
            spread
        }
        check(pages.isNotEmpty())
        destinationDir.resolve("sangetsuki-long/book.json")
            .writeText(JsonOutput.toJson(mapOf("pages" to pages)))
    }
}
android.sourceSets["main"].assets.srcDir(readerAssets)
android.androidResources.noCompress += listOf("glb", "m4a")
tasks.named("preBuild").configure { dependsOn(syncBook) }
apply(from = "reader-colors.gradle.kts")
tasks.named<Sync>("syncBook") {
    inputs.files("../../pipeline/reader_valley.py", "../../pipeline/reader_poses.py")
    doLast {
        val spreads = destinationDir.resolve("sangetsuki-long/build/reader")
        ProcessBuilder("python3",file("../../pipeline/reader_poses.py").canonicalPath, spreads.path)
            .inheritIO().start().waitFor().let { check(it == 0) }
        val asset = destinationDir.resolve("sangetsuki-long/hilltop.glb")
        val source = manuscript.parentFile.resolve(hilltop)
        ProcessBuilder("python3",file("../../pipeline/reader_valley.py").canonicalPath, source.path, asset.path)
            .inheritIO().start().waitFor().let { check(it == 0) }
    }
}
