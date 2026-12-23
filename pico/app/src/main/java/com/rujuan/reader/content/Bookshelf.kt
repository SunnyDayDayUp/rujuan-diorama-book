package com.rujuan.reader.content

import android.util.Log
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.content.setAccessibilityActions
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.data.InteractionKind
import com.pico.spatial.ui.foundation.gesture.detectSpatialPointerEvent
import com.rujuan.reader.ReadingSession
import kotlinx.coroutines.launch
import kotlin.math.abs

private data class Grip(val id: Long, val copy: Entity, val start: Vector3, val rest: Vector3)

@Composable
internal fun Bookshelf(session: ReadingSession) {
    val context = LocalContext.current
    val library = remember(context) {
        val raw = context.assets.open("library.json").bufferedReader().use { it.readText() }
        val entries = org.json.JSONArray(raw)
        List(entries.length()) { i ->
            val item = entries.getJSONObject(i)
            Edition(item.getString("id"), item.getString("title"), item.optBoolean("locked", false))
        }
    }
    var batch by remember { mutableIntStateOf(0) }
    val shelves = library.chunked(5)
    val startup = library.autoOpen(session.featured)
    key(batch) {
        ShelfRow(session, shelves[batch], startup, batch, shelves.size) { batch = (batch + 1) % shelves.size }
    }
}

@Composable
private fun ShelfRow(session: ReadingSession, library: List<Edition>, startup: Edition?, batch: Int, count: Int, more: () -> Unit) {
    val context = LocalContext.current
    val root = remember { Entity() }
    val copies = remember { mutableMapOf<Entity, Edition>() }
    var space by remember { mutableStateOf<SpatialCoordinateSpaceConverter?>(null) }
    val scope = rememberCoroutineScope()
    var picking by remember { mutableStateOf<Edition?>(null) }
    var gripping by remember { mutableStateOf(false) }

    fun pick(copy: Entity, rest: Vector3): Boolean {
        val edition = copies[copy] ?: return false
        if (edition.locked || picking != null || session.space == null) {
            copy.transform.position = rest
            return false
        }
        picking = edition
        scope.launch {
            val from = copy.transform.position
            val to = Vector3(from.x, from.y, rest.z + .183f)
            animateFor(195) { t -> copy.transform.position = Vector3.lerp(from, to, smooth(t)) }
            if (!session.take(edition, copy)) {
                copy.transform.position = rest
                picking = null
            }
        }
        return true
    }

    DisposableEffect(root) {
        onDispose {
            copies.clear()
            root.destroy()
        }
    }

    SpatialView(
        modifier = Modifier.fillMaxSize().pointerInput(root) {
            var held: Grip? = null
            try {
                detectSpatialPointerEvent(context, targetedToEntity = TargetEntity.any()) { points ->
                    val converter = space ?: return@detectSpatialPointerEvent false
                    if (picking != null) return@detectSpatialPointerEvent true
                    // Capture once on pinch down, so passing another spine cannot change books.
                    if (held == null) {
                        val p = points.firstOrNull {
                            it.isDownEvent() && it.kind != InteractionKind.Poke && it.targetedEntity in copies
                        } ?: return@detectSpatialPointerEvent false
                        val copy = p.targetedEntity ?: return@detectSpatialPointerEvent false
                        held = Grip(p.pointerId.value, copy, converter.point(p), copy.transform.position)
                        gripping = true
                    }
                    val grip = checkNotNull(held)
                    val p = points.find { it.pointerId.value == grip.id }
                    if (p != null && p.pressed) {
                        val delta = converter.point(p) - grip.start
                        val pull = maxOf(delta.z, abs(delta.x), abs(delta.y)).coerceIn(0f, .15f)
                        grip.copy.transform.position = grip.rest + Vector3(
                            delta.x.coerceIn(-.06f, .06f),
                            delta.y.coerceIn(0f, .012f),
                            .02f + pull
                        )
                    } else {
                        held = null
                        gripping = false
                        if (p?.isUpEvent() == true) pick(grip.copy, grip.rest)
                        else grip.copy.transform.position = grip.rest
                    }
                    true
                }
            } finally {
                if (copies.isNotEmpty()) held?.let { it.copy.transform.position = it.rest }
                gripping = false
            }
        },
        attachments = {
            AttachmentPanel(id = "pick") {
                Glass {
                    if (count > 1 && !gripping && picking == null) {
                        Button(onClick = more) { Text("换一排　${batch + 1} / $count") }
                    }
                    Text(when {
                        picking != null -> "《${picking?.title}》"
                        gripping -> "松手，书会飘到面前"
                        library.any { it.locked } -> "捏住书脊向外取书　·　灰锁书籍暂不可读"
                        else -> "单手捏住书脊，向外取书"
                    })
                }
            }
        },
        initial = { content, panels ->
            space = content
            content.addEntity(root)
            val cabinet = Entity.loadSuspend("asset://cabinet.glb")
            // Deepen the shelf along its authored Z axis (GLB Y) for upright books.
            cabinet.transform.setPosition(Vector3(0f, .056f, -.024f))
                .setScaleVector(Vector3(1f, 1.9f, 1f))
                .setEulerAngles(EulerAngles(90f, 0f, 0f))
            root.addChild(cabinet)
            panels.entity("pick")?.let {
                it.transform.position = Vector3(0f, -.225f, .13f)
                it.scale(1.85f)
                root.addChild(it)
            }
            library.forEachIndexed { index, edition ->
                val binding = Binding(root)
                val copy = binding.root
                val x = shelfX(index, library.size)
                copy.transform.setPosition(Vector3(x, .056f, -.008f))
                    .setEulerAngles(EulerAngles(0f, 90f, 0f))
                binding.load(edition)
                copy.components.set(AccessibilityComponent(label = edition.accessibleLabel).apply {
                    isAccessibilityElement = true
                })
                if (edition.locked) {
                    // Front of a shelved spine is +Z. Keep the title above the lock.
                    val lock = Entity.loadSuspend("asset://shelf-lock.glb")
                    lock.transform.position = Vector3(x, -.043f, .137f)
                    root.addChild(lock)
                    // A shell has no hit target, gesture capture or accessibility action.
                    return@forEachIndexed
                }
                copy.target(Vector3(.266f, .32f, .095f))
                copies[copy] = edition
                content.setAccessibilityActions(copy, "shelf.${edition.id}") {
                    onClick(label = "取书") { pick(copy, copy.transform.position) }
                }
            }
            Log.i(TAG, "Library ready ${library.map { it.id }} locked=${library.filter { it.locked }.map { it.id }}")
            copies.entries.firstOrNull { it.value == startup }?.let { (copy, _) ->
                session.featured = null
                kotlinx.coroutines.delay(1550)
                if (!gripping && picking == null) pick(copy, copy.transform.position)
            }
        }
    )
}
