import java.nio.ByteBuffer
import java.nio.ByteOrder
import groovy.json.JsonOutput
import groovy.json.JsonSlurper

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.compose.compiler)
}

// A handoff checkout is pinned to its reader. The complete repository retains
// its regular library unless a developer selects the snow build explicitly.
val deliveryFile = rootProject.file("pico/handoff.json")
val delivery = if (deliveryFile.isFile) JsonSlurper().parse(deliveryFile) as Map<*, *> else null
val handoffReader = delivery?.get("reader") as? String
require(delivery == null || handoffReader?.matches(Regex("[a-z0-9][a-z0-9_-]{0,63}")) == true)
val snowBook = if (delivery != null) handoffReader == "window-snow"
    else providers.gradleProperty("snowBook").orNull == "true"
val snowDelivery = snowBook && delivery != null
val workshopSample = providers.gradleProperty("cloudWorkshop").orNull == "true"

require(!snowBook || !workshopSample) { "Choose one preview at a time" }

android {
    namespace = "com.rujuan.reader"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.rujuan.reader"
        minSdk = 35
        targetSdk = 35
        versionCode = 3
        versionName = "1.2"
        manifestPlaceholders["readerApp"] = "com.rujuan.reader.platform.SpatialApplication"
        manifestPlaceholders["readerStyle"] = "1"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk { abiFilters.add("arm64-v8a") }
    }

    if (snowBook) {
        sourceSets.getByName(if (snowDelivery) "main" else "debug").apply {
            java.srcDirs("src/workshop/java", "src/snow/java")
        }
        sourceSets.getByName("debug").res.srcDir("src/snow/res")
        if (snowDelivery) sourceSets.getByName("release").res.srcDir("src/snow/res")
        sourceSets.maybeCreate(if (snowDelivery) "test" else "testDebug").java.srcDirs("src/testWorkshop/java", "src/testSnow/java")
    }
    if (workshopSample) {
        sourceSets.getByName("debug").apply {
            java.srcDir("src/workshop/java")
            res.srcDir("src/workshop/res")
        }
        sourceSets.maybeCreate("testDebug").java.srcDir("src/testWorkshop/java")
    }
    buildTypes {
        getByName("debug") {
            if (snowBook) {
                applicationIdSuffix = ".snow"
                versionNameSuffix = "-snow"
                manifestPlaceholders["readerApp"] = "com.rujuan.reader.content.SnowApplication"
            }
            if (workshopSample) {
                applicationIdSuffix = ".workshop.layers"
                versionNameSuffix = "-cloud"
                manifestPlaceholders["readerApp"] = "com.rujuan.reader.content.WorkshopApplication"
                manifestPlaceholders["readerStyle"] = "3"
            }
        }
        release {
            if (snowDelivery) {
                applicationIdSuffix = ".snow"
                versionNameSuffix = "-snow"
                manifestPlaceholders["readerApp"] = "com.rujuan.reader.content.SnowApplication"
            }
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

// Gradle-only cloud build. Copy just the selected book resources, never editorial history.
val studioRoot = rootProject.projectDir
val sourceAssets = file("src/main/assets")
val prepared = file("../spatial")
fun readMap(src: File) = JsonSlurper().parse(src, "UTF-8") as Map<*, *>

fun packageLibrary(output: File, debug: Boolean) {
    val catalog = if (handoffReader == null) readMap(studioRoot.resolve("library.json"))
        else mapOf(handoffReader to "release")
    require(catalog.isNotEmpty() && catalog.values.all { it == "debug" || it == "release" })
    val editions = mutableListOf<Map<String, String>>()
    fun put(source: File, relative: String): String {
        check(source.isFile) { "Missing reader asset: $source" }
        val dest = output.resolve(relative)
        source.copyTo(dest, overwrite = true)
        if (dest.extension == "glb" && relative.contains("/pages/")) expandVertexColors(dest)
        return relative
    }
    for ((key, mode) in catalog) {
        if (!debug && mode != "release") continue
        val slug = key.toString()
        require(slug.matches(Regex("[a-z0-9][a-z0-9_-]{0,63}")))
        val folder = studioRoot.resolve("stories/$slug")
        val book = readMap(folder.resolve("book.json"))
        val title = book["title"] as String
        val art = book["assets"] as Map<*, *>
        val classic = slug == "sangetsuki-long"
        val ready = if (classic) sourceAssets else folder.resolve("reader")
        val config = folder.resolve("reader-config.json").takeIf { it.exists() }?.let { readMap(it) }
        val eyes = config?.get("eyes") as? Map<*, *>
        val prefix = "books/$slug"
        val hint = "Run python3 pipeline/prepare_book.py $slug"
        if (!classic) {
            check(book["approved"] == true && book["artChoice"] != null) { "Unapproved book: $slug" }
            check(ready.resolve("title.txt").let { it.isFile && it.readText() == title }) { hint }
        }
        for (part in listOf("cover", "spine", "back")) {
            put(ready.resolve("$part.glb"), "$prefix/$part.glb")
        }
        val timeline = readMap(ready.resolve("narration/timeline.json"))
        val seen = mutableSetOf<String>()
        val pages = (book["pages"] as List<*>).map { entry ->
            val page = entry as Map<*, *>
            val id = page["id"] as String
            require(id.matches(Regex("[a-z0-9][a-z0-9_-]{0,63}")) && seen.add(id))
            val seconds = (page["seconds"] as Number).toInt()
            fun asset(kind: String): File {
                val item = art["$id-$kind"] as? Map<*, *> ?: error("Missing $slug/$id-$kind")
                val path = item["model"].toString()
                check(item["approved"] == true && path.matches(Regex("media/[a-f0-9]{64}[.]glb"))) {
                    "Missing approved model: $slug/$id-$kind"
                }
                return folder.resolve(path)
            }
            val mini = when {
                !classic -> asset("mini")
                id == "look-back" -> folder.resolve("build/look-back-v0.8.glb")
                else -> prepared.resolve("reader/$id.glb")
            }
            val cues = timeline[id] as? List<*> ?: error("Missing cues: $slug/$id. $hint")
            val voice = (page["voice"] as String).lines().joinToString("") { it.substringAfter("｜") }
            val spoken = cues.joinToString("") { (it as Map<*, *>)["text"].toString() }
            check(spoken == voice && ((cues.lastOrNull() as? Map<*, *>)?.get("end") as? Number
                ?: 0).toInt() <= seconds * 1000 + 300) { "Stale narration: $slug/$id. $hint" }
            if (cues.isNotEmpty()) put(ready.resolve("narration/$id.m4a"), "$prefix/narration/$id.m4a")
            val spread = mutableMapOf<String, Any>(
                "id" to id, "text" to page["text"].toString(), "seconds" to seconds,
                "model" to put(mini, "$prefix/pages/$id/mini.glb"),
                "holdLast" to (classic && id == "night-road")
            )
            if ((page["panorama"] as String).isNotBlank()) {
                val pano = if (classic && id == "look-back") {
                    val hash = prepared.resolve("panorama.sha256").readText().trim()
                    check((art["look-back-pano"] as Map<*, *>)["prototype"] == "media/$hash.glb") {
                        "Run python3 pipeline/prepare_spatial.py"
                    }
                    prepared.resolve("hilltop.glb")
                } else asset("pano")
                spread["panorama"] = put(pano, "$prefix/pages/$id/panorama.glb")
                val eye = eyes?.get(id) as? List<*> ?: if (classic) listOf(0,5.61,2.4) else listOf(0,1.6,0)
                require(eye.size == 3 && eye.all { it is Number })
                spread["eye"] = eye
            }
            spread
        }
        require(pages.isNotEmpty() && timeline.keys == seen) { "Stale page list: $slug. $hint" }
        output.resolve("$prefix/narration").mkdirs()
        output.resolve("$prefix/narration/timeline.json").writeText(JsonOutput.toJson(timeline))
        output.resolve("$prefix/book.json").writeText(JsonOutput.toJson(mapOf("pages" to pages)))
        editions.add(mapOf("id" to slug, "title" to title))
    }
    require(editions.isNotEmpty()) { "Empty PICO shelf" }
    output.resolve("library.json").writeText(JsonOutput.toJson(editions))
}

// Do not read book.json, narration or any page from a locked title. A checkout
// with a handoff manifest must build from the three explicitly exported boards.
fun writeShelf(output: File, snow: Boolean) {
    val profile = delivery ?: if (snow) readMap(studioRoot.resolve("pico/shelves/window-snow.json")) else return
    val reader = profile["reader"] as String
    val locked = profile["locked"] as Map<*, *>
    require(reader !in locked && (reader == "window-snow") == snow)
    require(reader.matches(Regex("[a-z0-9][a-z0-9_-]{0,63}")))
    val title = readMap(studioRoot.resolve("stories/$reader/book.json"))["title"] as String
    val rows = mutableListOf<Map<String, Any>>(mapOf("id" to reader, "title" to title))
    if (locked.isNotEmpty()) {
        sourceAssets.resolve("shelf-lock.glb").copyTo(output.resolve("shelf-lock.glb"), overwrite = true)
    }
    for ((key, label) in locked) {
        require(key is String && key.matches(Regex("[a-z0-9][a-z0-9_-]{0,63}")))
        require(label is String && label.isNotBlank())
        val shell = studioRoot.resolve("pico/shells/$key")
        val source = when {
            delivery != null || shell.isDirectory -> shell
            key == "sangetsuki-long" -> sourceAssets
            else -> studioRoot.resolve("stories/$key/reader")
        }
        for (part in listOf("cover.glb", "back.glb", "spine.glb")) {
            val input = source.resolve(part)
            check(input.isFile && input.canonicalFile == input.absoluteFile) { "Missing binding $key/$part" }
            val board = input.copyTo(output.resolve("books/$key/$part"), overwrite = true)
            expandVertexColors(board)
        }
        rows.add(mapOf("id" to key, "title" to label, "locked" to true))
    }
    output.resolve("library.json").writeText(JsonOutput.toJson(rows))
}

android.sourceSets["main"].assets.setSrcDirs(emptyList<String>())
android.androidResources.noCompress += listOf("glb", "m4a", "wav")
if (snowBook) {
    val prepare = tasks.register<Exec>("prepareSnowReader") {
        workingDir(studioRoot)
        commandLine("python3", "-B", "stories/window-snow/snow-reader/prepare.py",
            layout.buildDirectory.dir("snowReader").get().asFile.absolutePath, "--assets-only")
    }
    tasks.matching { it.name == "preDebugBuild" || (snowDelivery && it.name == "preReleaseBuild") }
        .configureEach { dependsOn(prepare) }
}
for (variant in listOf("debug", "release")) {
    val name = variant.replaceFirstChar { it.uppercase() }
    val generated = layout.buildDirectory.dir("generated/readerAssets/$variant")
    val sync = tasks.register<Sync>("sync${name}Library") {
        val snow = snowBook && (variant == "debug" || snowDelivery)
        val sample = snow || (workshopSample && variant == "debug")
        if (sample) {
            val assets = studioRoot.resolve("stories/window-snow/workshop/assets")
            from(assets) { include("*.glb", "*.wav", "layout.json"); into("workshop") }
        }
        if (!sample || snow) from(sourceAssets) { include("cabinet.glb") }
        into(generated)
        // Re-evaluate the manuscript and all indirect model references even after deselection.
        outputs.upToDateWhen { false }
        doLast {
            if (sample) {
                val folder = destinationDir.resolve("workshop")
                check(folder.resolve("layout.json").isFile) { "Build the workshop assets first" }
                folder.listFiles().orEmpty().filter { it.extension == "glb" }.forEach(::expandVertexColors)
            } else packageLibrary(destinationDir, variant == "debug")
            if (snow || !sample) writeShelf(destinationDir, snow)
        }
    }
    if (snowBook && (variant == "debug" || snowDelivery)) {
        android.sourceSets[variant].assets.srcDir(layout.buildDirectory.dir("snowReader"))
    }
    android.sourceSets[variant].assets.srcDir(generated)
    tasks.matching { it.name == "pre${name}Build" }.configureEach { dependsOn(sync) }
}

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
