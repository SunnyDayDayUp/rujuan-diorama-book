package com.rujuan.reader.content

import android.content.Context
import android.os.SystemClock
import android.util.Log
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.platform.LengthUnit
import com.pico.spatial.ui.platform.LocalPhysicalLengthConverter
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.animation.AnimationPlaybackController
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.content.setAccessibilityActions
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialPointerEvent
import com.pico.spatial.ui.foundation.gesture.detectSpatialScaleGesture
import com.pico.spatial.ui.platform.containers.LocalWindowContainerParamsUpdater
import com.pico.spatial.ui.platform.resize.CaptionBarType
import com.rujuan.reader.ReadingSession
import kotlinx.coroutines.*
import org.json.JSONObject

internal data class Panorama(val path: String, val eye: Vector3, val durationMs: Long)
internal data class Page(
    val id: String, val text: String, val path: String, val cues: List<Cue>,
    val audio: String, val panorama: Panorama?, val holdLast: Boolean, val seconds: Int = 0,
    val spread: String = id, val title: String = "", val startMs: Int = 0, val lastShot: Boolean = true,
    val roomScale: Boolean = false
)

private suspend fun readPages(context: Context, edition: Edition) = withContext(Dispatchers.IO) {
    val raw = context.assets.open(edition.asset("book.json")).bufferedReader().use { it.readText() }
    val timeline = context.assets.open(edition.asset("narration/timeline.json")).bufferedReader().use {
        JSONObject(it.readText())
    }
    val pages = JSONObject(raw).getJSONArray("pages")
    List(pages.length()) { i ->
        val page = pages.getJSONObject(i)
        val id = page.getString("id")
        val spread = page.optString("spread", id)
        val cut = page.optJSONArray("cuts")?.getJSONObject(0)
        val lines = timeline.getJSONArray(spread)
        // The original start identifies a recording. Reordered dialogue may
        // play after the last frame, but must still stay on its own page.
        val start = (cut?.getInt("start") ?: 0) * 1000
        val local = (0 until lines.length()).mapNotNull { index ->
            val cue = lines.getJSONObject(index)
            val at = cue.getInt("start")
            val extra = cue.optString("extraId").takeIf { it.isNotEmpty() }
            if (extra != null) require(extra.matches(Regex("extra-[a-f0-9]{16}")))
            if (cue.has("pageId")) {
                if (cue.getString("pageId") != id) return@mapNotNull null
            } else if (cut != null && at !in start until cut.getInt("end") * 1000) return@mapNotNull null
            Cue(cue.getString("speaker"), cue.getString("text"), at, cue.getInt("end"), extra,
                cue.optInt("sourceStart", at), cue.optBoolean("branchOnly"))
        }
        Page(id, page.getString("text"), "asset://${page.getString("model")}", local,
            edition.asset("narration/$id.m4a"), page.optString("panorama").takeIf { it.isNotBlank() }?.let {
            val eye = page.getJSONArray("eye")
            Panorama("asset://$it", Vector3(eye.getDouble(0).toFloat(), eye.getDouble(1).toFloat(),
                eye.getDouble(2).toFloat()), page.getLong("seconds") * 1000)
        }, page.optBoolean("holdLast"), page.optInt("seconds"), spread, page.optString("title"),
            start, pages.optJSONObject(i+1)?.optString("spread") != spread, page.optBoolean("roomScale"))
    }
}

@Composable
internal fun Reader(session: ReadingSession, returnToShelf: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val reader = remember {
        BookReader(scope, context).also { it.performance = session.performance?.invoke(it, session, scope, context) }
    }
    reader.paperScale = .42f / LocalPhysicalLengthConverter.current.dpToLength(496.dp, LengthUnit.Meters)
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    if (session.performance != null) {
        val params = LocalWindowContainerParamsUpdater.current
        LaunchedEffect(reader.onPaper) {
            params.setCaptionBarType(if (reader.onPaper) CaptionBarType.AutomaticHide else CaptionBarType.Default)
        }
    }
    if (session.immersive == null) HandPageTurns(reader, lifecycle, session)
    DisposableEffect(reader, lifecycle) {
        val observer = LifecycleEventObserver { _, _ ->
            val active = lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)
            reader.narration.setResumed(active)
            reader.performance?.resumed(active)
        }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    DisposableEffect(reader) { onDispose { reader.dispose() } }
    SpatialView(
        modifier = Modifier.fillMaxSize()
            .pointerInput(reader) {
                val pinch = PinchScale()
                detectSpatialScaleGesture(
                    context,
                    targetedToEntity = TargetEntity.any(),
                    onScaleStart = { pinch.reset(); reader.scaling = true },
                    onScaleEnd = { pinch.reset(); reader.endScale() },
                    onScaleCancel = { pinch.reset(); reader.endScale() }
                ) {
                    val delta = pinch.advance(it.scaleValue)
                    if (session.immersive == null && delta != 1f) reader.resize(reader.zoom * delta)
                }
            }
            .pointerInput(reader) {
                var stroke: BookStroke? = null
                var start = Vector3.ZERO
                detectSpatialPointerEvent(context, targetedToEntity = TargetEntity.any()) { pointers ->
                    val p = pointers.singleOrNull()
                    if (p == null || session.immersive != null || reader.busy || reader.adjusting || reader.scaling ||
                        !lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
                        // A second pinch transfers control to the scale recognizer.
                        stroke = null
                        reader.dragging = false
                    } else if (p.isDownEvent() && p.targetedEntity != null) {
                        val point = reader.space.point(p)
                        start = point
                        stroke = BookStroke(p.pointerId.value, p.uptimeMillis, reader.index >= 0,
                            p.targetedEntity == reader.centre, point.x, point.y)
                        reader.dragging = true
                    } else {
                        val drag = stroke
                        if (drag != null && drag.id == p.pointerId.value) {
                            if (p.isUpEvent()) {
                                reader.dragging = false
                                val action = drag.release(p.uptimeMillis)
                                val performance = reader.performance
                                if (performance != null && reader.index >= 0) {
                                    val end = reader.space.point(p)
                                    if (drag.isTap(p.uptimeMillis)) performance.touch(start)
                                    else if (!performance.drag(start,end)) reader.finishDrag(action)
                                } else reader.finishDrag(action)
                                stroke = null
                            } else if (p.pressed) {
                                val point = reader.space.point(p)
                                drag.move(point.x, point.y)
                            }
                        }
                    }
                    false
                }
            },
        attachments = {
            AttachmentPanel(id = "controls") { BookControls(reader, returnToShelf) }
            AttachmentPanel(id = "narration") { SpokenText(reader.narration) }
        },
        initial = { content, panels ->
            reader.space = content
            content.addEntity(reader.volumeRoot)
            val captions = checkNotNull(panels.entity("narration"))
            reader.captions = captions
            captions.scale(1.58f)
            reader.origin.addChild(captions)
            val panel = checkNotNull(panels.entity("controls"))
            panel.enabled = false
            reader.toolbar = panel
            reader.placeToolbar()
            panel.scale(1.41f)
            reader.origin.addChild(panel)
            val edition = checkNotNull(session.selection)
            reader.pages = readPages(context, edition)
            reader.binding.load(edition)
            reader.centre.components.set(AccessibilityComponent(label = "展开《${edition.title}》").apply {
                isAccessibilityElement = true
            })
            reader.centre.target(Vector3(.14f, .195f, .009f))
            content.setAccessibilityActions(reader.centre, "reader.cover") {
                onClick(label = "展开阅读") { reader.open() }
            }
            reader.arrive(session)
            panel.enabled = true
        }
    )
}

internal class BookReader(private val scope: CoroutineScope, context: Context) {
    var performance: StoryPlayback? = null
    var onPaper by mutableStateOf(false)
        private set
    var paperScale = 1f
    fun letterMode(panel: (@Composable () -> Unit)?) {
        // Use the active reader window for clickable text. A mixed-stage
        // attachment behind this volume can be visible but miss ray input.
        onPaper = panel != null
        stageControls = panel
        book.enabled = !onPaper
        captions?.enabled = !onPaper
        toolbar?.scale(if (onPaper) paperScale else 1.41f)
        placeToolbar()
    }
    var stageControls by mutableStateOf<(@Composable () -> Unit)?>(null)
    fun stageMode(show: Boolean) {
        book.enabled = !show
        if (show) {
            origin.transform.position = Vector3.ZERO
            toolbar?.transform?.position = Vector3(0f,-.472f,.55f)
        }
        else {
            stageControls = null
            placeToolbar()
        }
    }
    val narration = Narration(context.assets, scope)
    lateinit var space: SpatialCoordinateSpaceConverter
    private var rotation = Quat.identity()
    private val preferences = context.getSharedPreferences("reading", Context.MODE_PRIVATE)
    var toolbar: Entity? = null
    var gapCm by mutableIntStateOf(preferences.getInt("toolbarGapCm", 3).coerceIn(1, 20))
        private set
    var adjusting by mutableStateOf(false)
        private set
    var yaw by mutableFloatStateOf(0f)
        private set
    var pitch by mutableFloatStateOf(0f)
        private set
    var dragging = false
    var scaling = false
    private var ignoreSweepUntil = 0L
    var handsAvailable by mutableStateOf(false)
    private var layAngle = 0f
    // Pointer samples are local to the volume, before the reading group offset.
    val volumeRoot = Entity()
    val origin = volumeRoot.child()
    var captions: Entity? = null
    private val book = origin.child()
    private val base get() = if (performance == null) BookSize.BASE else 1.77f
    val binding = Binding(book)
    val centre = binding.root.child()
    val spread = book.child()
    private val hitArea = spread.child()
    private var bounds = SpreadBounds()
    private var current: Entity? = null
    val valley = ValleyPlayback(scope)
    private val ahead = SpreadPreload(scope)
    var pages = emptyList<Page>()
    var index by mutableIntStateOf(-1)
        private set
    var zoom by mutableFloatStateOf(1f)
        private set
    var busy by mutableStateOf(true)
        private set
    var error by mutableStateOf(false)
        private set
    private var requested = 0
    private var job: Job? = null

    init {
        book.enabled = false
        book.scale(BookSize.BASE)
        // The shallow central hit area sits just above the full cover's scale target.
        centre.transform.position = Vector3(0f, 0f, .032f)
        binding.root.target(Vector3(.25f, .32f, .052f))
        spread.enabled = false
        spread.transform.position = Vector3(0f, -.025f, 0f)
        hitArea.apply {
            transform.position = Vector3(0f, .085f, 0f)
            target(Vector3(.50f, .17f, .32f))
        }
        pose(0f)
    }

    suspend fun arrive(session: ReadingSession) {
        book.scale(base)
        // Measure the OS-placed window after its first layout, never follow the head.
        withFrameNanos { }
        val stage = checkNotNull(session.space)
        valley.stage = stage
        val flight = checkNotNull(session.traveller)
        val start = checkNotNull(session.start)
        animateFor(840) { t ->
            start.towards(book.poseIn(stage), smooth(t)).applyTo(flight.root)
        }
        flight.root.enabled = false
        book.enabled = true
        busy = false
        ahead.prepare(pages.first().path)
        Log.i(TAG, "Cover ready at ${book.poseIn(stage).position}")
    }

    fun resize(value: Float) {
        if (busy || adjusting) return
        zoom = BookSize.clamp(zoom, value)
        book.scale(base * zoom)
        placeToolbar()
    }

    fun endScale() {
        scaling = false
        ignoreSweepUntil = SystemClock.uptimeMillis() + 450
    }

    fun acceptsSweep(ms: Long) = !dragging && !scaling && !busy && !adjusting &&
        index >= 0 && ms >= ignoreSweepUntil

    fun sweep(action: BookStroke.Action) {
        if (action == BookStroke.Action.NONE) return
        ignoreSweepUntil = SystemClock.uptimeMillis() + 900
        Log.i(TAG, "Hand sweep $action")
        finishDrag(action)
    }

    fun toggleAdjust() {
        if (busy) return
        adjusting = !adjusting
        dragging = false
        ignoreSweepUntil = SystemClock.uptimeMillis() + 400
        if (performance != null) performance?.adjusting(adjusting)
        if (adjusting) placeToolbar() else saveGap()
    }

    // Only toolbar controls call this function. Keep the slider stationary
    // until release, even while the book is turning through a full revolution.
    fun setAngles(horizontal: Float, vertical: Float) {
        if (!adjusting) return
        yaw = horizontal.coerceIn(-180f, 180f)
        pitch = vertical.coerceIn(-180f, 180f)
        rotation = EulerAngles(pitch, yaw, 0f).toQuat()
        orient()
    }

    fun changeGap(cm: Int) { gapCm = cm.coerceIn(1, 20) }

    fun saveGap() {
        preferences.edit().putInt("toolbarGapCm", gapCm).apply()
        placeToolbar()
    }

    fun placeToolbar() {
        if (onPaper) {
            origin.transform.position = Vector3.ZERO
            toolbar?.transform?.position = Vector3(0f,0f,.27f)
            return
        }
        val orientation = orientation()
        val y = toolbarY(index >= 0, zoom,
            orientation.rotateVector(Vector3(1f, 0f, 0f)).y,
            orientation.rotateVector(Vector3(0f, 1f, 0f)).y,
            orientation.rotateVector(Vector3(0f, 0f, 1f)).y,
            gapCm, adjusting, bounds)
        val z = if (index >= 0) (.04f + bounds.halfDepth * BookSize.BASE * zoom)
            .coerceIn(.405f, .55f) else .405f
        val adjusted = if (performance == null) y else if (index < 0) y-.079f else
            maxOf(-.473f,y-.148f*zoom)
        if (performance != null) {
            origin.transform.position = Vector3(0f, snowOriginY(adjusted), 0f)
            captions?.transform?.position = Vector3(snowCaptionX(zoom, bounds.halfWidth), .112f, .32f)
        } else {
            captions?.transform?.position = Vector3(0f, .444f, .285f)
        }
        toolbar?.transform?.position = Vector3(0f, adjusted, z)
    }

    fun pointInSpread(position: Vector3): Vector3 = spread.convertPositionFrom(position, volumeRoot)
    private fun measureSpread(page: Entity) {
        // Measure once before animation, excluding zoom and rotation. A passing
        // character should never move the controls during reading.
        val box = page.getVisualBounds(book)
        val low = box.min
        val high = box.max
        bounds = SpreadBounds(
            maxOf(-low.x, high.x), maxOf(-low.z, high.z), -low.y, high.y
        ).bounded()
        if (performance != null) hitArea.transform.position = Vector3(0f,.15f,0f)
        hitArea.transform.scaleVector = Vector3(bounds.halfWidth / .25f,
            if (performance != null) 1.92f else 1f, bounds.halfDepth / .16f)
        Log.i(TAG, "Spread ${index + 1} $bounds")
    }

    private fun orientation() = rotation * EulerAngles(layAngle, 0f, 0f).toQuat()

    private fun orient() {
        book.transform.setQuaternion(orientation())
    }

    fun finishDrag(action: BookStroke.Action) {
        Log.i(TAG, "Gesture $action")
        when (action) {
            BookStroke.Action.OPEN -> open()
            BookStroke.Action.NEXT -> go(index + 1)
            BookStroke.Action.PREVIOUS -> go(index - 1)
            else -> Unit
        }
    }

    private fun pose(t: Float) {
        val lay = smooth(t)
        // Keep both leaves coplanar, tilted together so the foreground does
        // not hide the road when the window starts at eye level.
        book.transform.setPosition(Vector3(0f, .044f - .054f * lay, .224f - (if (performance == null) .19f else .116f)*lay))
        layAngle = (if (performance == null) 23f else 14f) * lay
        orient()
        binding.unfold(t)
    }

    fun open(): Boolean {
        if (index >= 0 || busy || adjusting) return false
        go(0)
        return true
    }

    fun retry() = go(requested)

    fun go(to: Int) {
        if (busy || adjusting || to !in pages.indices || (to == index && !error)) return
        dragging = false
        performance?.leave(pages[to])
        narration.stop()
        valley.leave(keep = pages[to].panorama)
        requested = to
        busy = true
        error = false
        job = scope.launch {
            var pending: Entity? = null
            try {
                // Keep the old page intact until the new one is available.
                // Consecutive shots may seek the same GLB. Keep the entity
                // attached and let the performance reset its joint tracks.
                val reuse = performance != null && current != null && pages[index].path == pages[to].path
                val page = if (reuse) checkNotNull(current) else ahead.take(pages[to].path)
                if (!reuse) pending = page
                ensureActive()
                page.enabled = false
                if (!reuse) {
                    if (pages[to].roomScale) valley.attachAtEye(page) else spread.addChild(page)
                }
                if (index < 0) {
                    centre.enabled = false
                    val from = rotation
                    animateFor(940) { t ->
                        rotation = Quat.slerp(from, Quat.identity(), smooth(t))
                        pose(t)
                    }
                    yaw = 0f
                    pitch = 0f
                    binding.root.enabled = false
                    spread.enabled = true
                }
                if (!reuse) current?.destroy()
                current = page
                pending = null
                page.enabled = true
                index = to
                if (!reuse && !pages[to].roomScale) measureSpread(page)
                ignoreSweepUntil = maxOf(ignoreSweepUntil, SystemClock.uptimeMillis() + 330)
                placeToolbar()
                if (performance == null) narration.play(pages[to])
                Log.i(TAG, "Page ${to + 1} visible at zoom=$zoom ${pages[to].path}")
                try {
                    val panorama = pages[to].panorama
                    val special = performance
                    if (special != null) special.enter(pages[to], page)
                    else if (panorama != null) valley.present(panorama, page)
                    else if (pages[to].holdLast) page.playScene { playback ->
                        // Imported clips loop. Hold the travellers at the near bend
                        // before the player wraps back to the mountain pass.
                        val end = playback.getDuration()
                        if (end > 0f) scope.launch {
                            delay((end * 1000).toLong() - 100)
                            if (current === page && playback.valid) {
                                playback.pause()
                                playback.setTime(end - .001f)
                            }
                        }
                    } else page.playScene()
                } catch (e: IllegalStateException) {
                    if (performance != null) throw e
                    Log.w(TAG, "Animation unavailable on page ${to + 1}", e)
                }
                pages.getOrNull(to + 1)?.takeUnless { performance != null && it.path == pages[to].path }?.let { next ->
                    if (next.panorama != null) valley.preload(next.panorama)
                    else ahead.prepare(next.path)
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.e(TAG, "Page load failed", e)
                if (onPaper) performance?.leave()
                error = true
            } finally {
                pending?.destroy()
                busy = false
            }
        }
    }

    fun closeCover() {
        if (busy || index < 0) return
        error = false
        performance?.leave()
        valley.leave()
        ahead.clear()
        narration.stop()
        busy = true
        job = scope.launch {
            spread.enabled = false
            current?.destroy()
            current = null
            binding.root.enabled = true
            // Return the title to the viewer even if the spread was upside down.
            val from = rotation
            animateFor(820) { t ->
                rotation = Quat.slerp(from, Quat.identity(), smooth(t))
                pose(1 - t)
            }
            centre.enabled = true
            index = -1
            yaw = 0f
            pitch = 0f
            placeToolbar()
            busy = false
        }
    }

    fun dispose() {
        job?.cancel()
        performance?.dispose()
        valley.leave()
        ahead.clear()
        narration.stop()
        volumeRoot.destroy()
    }
}

// Blender exports transform and morph tracks under one Scene clip. Some SDK
// imports put the tracks on child nodes instead of on the model root.
internal fun Entity.playScene(onStart: (AnimationPlaybackController) -> Unit = {}) {
    val clips = getAnimationResources()
    val scene = clips.firstOrNull { it.getName() == "Scene" } ?: clips.singleOrNull()
    if (scene != null) {
        onStart(playAnimation(scene))
    } else getChildren().forEach { it.playScene(onStart) }
}
