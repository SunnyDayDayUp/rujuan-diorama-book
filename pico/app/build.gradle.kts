import java.nio.ByteBuffer
import java.nio.ByteOrder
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
val prepared = file("../spatial")
val syncBook by tasks.registering(Sync::class) {
    inputs.file(prepared.resolve("panorama.sha256"))
    doFirst {
        check(hilltop == "media/" + prepared.resolve("panorama.sha256").readText().trim() + ".glb") {
            "Panorama changed. Run python3 pipeline/prepare_spatial.py from the repository root."
        }
    }
    inputs.file(manuscript)
    from(manuscript.parentFile) {
        include("build/look-back-v0.8.glb")
        into("sangetsuki-long")
    }
    from(prepared.resolve("reader")) {
        include("*.glb")
        into("sangetsuki-long/build/reader")
    }
    from(prepared.resolve("hilltop.glb")) {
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
// PICO 6.3's Assimp loader rejects normalized byte/short COLOR attributes.
// THREE.GLTFExporter gives each attribute its own view. Repack these views
// in the build copy only. Positions, textures and animation data stay verbatim.
@Suppress("UNCHECKED_CAST")
fun expandVertexColors(file: File) {
    val bytes = file.readBytes()
    val src = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
    check(src.int == 0x46546c67 && src.int == 2 && src.int == bytes.size)
    val headerSize = src.int
    check(src.int == 0x4e4f534a)
    val doc = JsonSlurper().parseText(String(bytes, 20, headerSize, Charsets.UTF_8)) as Map<*, *>
    val accessors = doc["accessors"] as List<MutableMap<String, Any>>
    val colors = mutableMapOf<Int, MutableMap<String, Any>>()
    for (mesh in doc["meshes"] as List<Map<*, *>>) {
        for (primitive in mesh["primitives"] as List<Map<*, *>>) {
            for ((key, index) in primitive["attributes"] as Map<String, Int>) {
                if (!key.startsWith("COLOR_")) continue
                val attr = accessors[index]
                if (attr["componentType"] == 5126) continue
                check(attr["normalized"] == true && attr["componentType"] in setOf(5121, 5123))
                colors[attr["bufferView"] as Int] = attr
            }
        }
    }
    if (colors.isEmpty()) return
    val views = doc["bufferViews"] as List<MutableMap<String, Any>>
    val binOffset = 28 + headerSize
    check(src.getInt(binOffset - 4) == 0x004e4942)
    val extra = colors.values.sumOf { (it["count"] as Int) * 16 }
    val bin = ByteBuffer.allocate(bytes.size - binOffset + extra).order(ByteOrder.LITTLE_ENDIAN)
    for ((i, view) in views.withIndex()) {
        val from = binOffset + (view["byteOffset"] as? Int ?: 0)
        view["byteOffset"] = bin.position()
        val attr = colors[i]
        if (attr == null) {
            bin.put(bytes, from, view["byteLength"] as Int)
        } else {
            check(accessors.count { it["bufferView"] == i } == 1 && "sparse" !in attr)
            val channels = when (attr["type"]) {
                "VEC3" -> 3
                "VEC4" -> 4
                else -> error("Unsupported vertex color in ${file.name}")
            }
            val step = if (attr["componentType"] == 5121) 1 else 2
            val start = from + (attr["byteOffset"] as? Int ?: 0)
            val stride = view["byteStride"] as? Int ?: (channels * step)
            val count = attr["count"] as Int
            repeat(count) { vertex ->
                var cursor = start + vertex * stride
                repeat(channels) {
                    val value = if (step == 1) (bytes[cursor].toInt() and 255) / 255f
                        else (src.getShort(cursor).toInt() and 65535) / 65535f
                    bin.putFloat(value)
                    cursor += step
                }
            }
            view["byteLength"] = count * channels * 4
            view["byteStride"] = channels * 4
            attr["componentType"] = 5126
            attr.keys.removeAll(setOf("normalized", "byteOffset", "min", "max"))
        }
        while (bin.position() % 4 != 0) bin.put(0)
    }
    (doc["buffers"] as List<MutableMap<String, Any>>).single()["byteLength"] = bin.position()
    val json = JsonOutput.toJson(doc).toByteArray()
    val length = (json.size + 3) and -4
    val header = ByteBuffer.allocate(28 + length).order(ByteOrder.LITTLE_ENDIAN)
    header.putInt(0x46546c67).putInt(2).putInt(header.capacity() + bin.position())
    header.putInt(length).putInt(0x4e4f534a).put(json)
    while (header.position() % 4 != 0) header.put(32)
    header.putInt(bin.position()).putInt(0x004e4942)
    file.outputStream().buffered().use {
        it.write(header.array())
        it.write(bin.array(), 0, bin.position())
    }
}

tasks.named<Sync>("syncBook") {
    doLast {
        destinationDir.resolve("sangetsuki-long").walkTopDown()
            .filter { it.extension == "glb" }.forEach(::expandVertexColors)
    }
}
