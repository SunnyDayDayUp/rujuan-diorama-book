package com.rujuan.reader.content

import android.app.Application
import android.content.Context
import android.media.SoundPool
import android.util.Log
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.content.setAccessibilityActions
import com.pico.spatial.ui.foundation.dsl.DefaultStage
import com.pico.spatial.ui.foundation.gesture.TargetEntity
import com.pico.spatial.ui.foundation.gesture.detectSpatialPointerEvent
import com.pico.spatial.ui.foundation.gesture.detectSpatialScaleGesture
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import com.pico.spatial.ui.foundation.dsl.launch
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import kotlin.math.*

/** Debug-only entry to the same PICO stage as the reader, without a release catalogue entry. */
class WorkshopApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        launch { DefaultStage { PicoTheme { WorkshopStage() } } }
    }
}

private class Audio(context: Context, book: WorkshopVisit?) {
    val pool = SoundPool.Builder().setMaxStreams(6).build()
    private val sounds = buildMap<String, Int> {
        fun load(path: String) = context.assets.openFd(path).use { pool.load(it, 1) }
        for (path in context.assets.list("workshop").orEmpty()) {
            if (path.endsWith(".wav")) put(path.removeSuffix(".wav"), load("workshop/$path"))
        }
        if (book != null) book.cues.forEachIndexed { i, cue ->
            if (cue != null) book.recording("cloud-${cue.sourceStart}")?.let { put("v$i", load(it)) }
        }
    }
    fun play(id: String, rate: Float = 1f, balance: Float = 0f): Int {
        val volume = if (id.startsWith("v")) .97f else .36f
        return pool.play(sounds[id] ?: return 0, volume * (1f - max(0f, balance)),
            volume * (1f + min(0f, balance)), 1, 0, rate)
    }
}

private class Director(val scope: CoroutineScope, context: Context, val book: WorkshopVisit?) {
    val world = WorkshopWorld(context.assets)
    val audio = Audio(context, book)
    val tracking = HMDTrackingProvider()
    // An SGS reader has already shown the full-size village. Enter at
    // the worktable and hand the street scene back to page 18 on exit.
    private val fromVillage = book?.reader?.pages?.any { it.roomScale } == true
    var state by mutableStateOf(WorkshopState(beat = if (fromVillage) Beat.MAIL else Beat.PAGE,
        outfit = book?.outfit ?: Outfit()))
        private set
    var busy by mutableStateOf(true)
    var more by mutableStateOf(false)
    var muted by mutableStateOf(book?.quiet ?: false)
    var message by mutableStateOf("")
    var failed by mutableStateOf(false)
    var speaking by mutableStateOf<Cue?>(null)
    var captionOnly by mutableStateOf(false)
    var resumed = true
    var disposed = false
    lateinit var panel: Entity
    var captions: Entity? = null
    private var voice: Job? = null
    private var stream = 0
    private var yaw = 0f
    private var hud = 0f
    private var view = Vector3.ZERO
    private var tracked = false
    private var epoch = 0L

    private fun fx(id: String, rate: Float = 1f, pan: Float = 0f) {
        if (!muted && resumed) audio.play(id, rate, pan)
    }

    private fun say(i: Int) {
        voice?.cancel()
        audio.pool.stop(stream)
        val cue = if (book == null) Cue(if (i == 2) "孩子" else "成人", lines[i], 0,
            listOf(3040, 1460, 3820, 2500, 2100, 2940)[i]) else book.cues[i]
        speaking = cue
        if (cue == null) return
        stream = if (!muted && resumed) audio.play("v$i") else 0
        captionOnly = stream == 0
        voice = scope.launch {
            delay((cue.end - cue.start).toLong())
            speaking = null
        }
    }

    private fun bearing(rotation: Quat): Float {
        val f = rotation.rotateVector(Vector3(0f, 0f, -1f))
        return Math.toDegrees(atan2(-f.x, -f.z).toDouble()).toFloat()
    }
    fun centre() {
        if (tracked) {
            val head = tracking.latestData.hmdPose
            view = head.position
            yaw = bearing(head.rotation)
        }
        hud = 0f
        world.anchor.transform.setPosition(view).setEulerAngles(EulerAngles(0f, yaw, 0f))
        world.face(0f)
    }
    private fun frame(nano: Long) {
        if (!resumed) return
        if (tracked) {
            val head = tracking.latestData.hmdPose
            val delta = (bearing(head.rotation) - yaw - hud + 540f) % 360 - 180
            // Leave enough slack to let the reader look at and press a button.
            if (abs(delta) > 10f) hud = (hud + (delta - 6f * sign(delta)) * .065f + 540f) % 360 - 180
        }
        val angle = EulerAngles(0f, hud + yaw, 0f).toQuat()
        if (state.beat == Beat.LETTER) {
            panel.transform.setPosition(view + angle.rotateVector(Vector3(0f,0f,-.76f))).setQuaternion(angle)
        } else panel.transform.setPosition(view + angle.rotateVector(Vector3(0f, if (book != null) .179f else if (more) -.142f else -.239f, -.684f)))
            .setQuaternion(angle * EulerAngles(-18f, 0f, 0f).toQuat())
        captions?.transform?.setPosition(view + angle.rotateVector(Vector3(0f,.211f,-.78f)))?.setQuaternion(angle)
        world.tick(state, (nano - epoch) * 1e-9f)
    }

    suspend fun run() {
        try {
            tracking.start()
            tracked = withTimeoutOrNull(1800) { tracking.dataFlow.first() } != null
            centre()
            frame(0)
            world.load(state)
            busy = false
            epoch = withFrameNanos { it }
            Log.i(TAG, "Cloud ready tracked=$tracked")
            if (fromVillage) say(1) else if (book != null) press("go")
            while (currentCoroutineContext().isActive) withFrameNanos { frame(it) }
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { fail(e) }
    }

    private fun fail(e: Exception) {
        Log.e(TAG, "Cloud scene could not load", e)
        failed = true
        busy = false
        message = "工坊没有打开，请重试。"
    }

    fun press(id: String): Boolean {
        if (disposed || !resumed || busy || failed) return false
        val old = state
        val next = old.act(id)
        if (old == next) return false
        busy = true
        if (fromVillage && next.beat == Beat.STREET) {
            book?.finish?.invoke(next.pattern, muted, next.outfit)
            return true
        }
        more = book != null && more && old.beat == Beat.DRESS && next.worn.size < clothes.size
        scope.launch {
            try {
                if (id == "go") fx("wind")
                if (id == "lodge") fx("bell", pan = .45f)
                if (id == "wish" || id == "fold" || id == "mirror") voice?.join()
                if (id == "clip") {
                    voice?.join()
                    fx("clip")
                }
                if (id == "leave") fx("wind")
                if (id == "turn") world.turn(next.flipped)
                if (id in cuts || id in WorkshopState.freeCuts) fx("tear")
                if (id == "open") fx("open")
                if (id == "dressAll" || id in clothes || id.startsWith("style:")) fx("dress", .84f + next.worn.size * .116f, if (clothes.keys.indexOf(id)<4) -.4f else .4f)
                if (next.outcome != old.outcome && next.outcome in listOf("ice","rain","warm")) {
                    fx(if (next.outcome == "ice") "ice" else "rain")
                }
                if (old.beat.set != next.beat.set) {
                    world.exit(id)
                    message = "正在翻开下一幕…"
                    if (id == "mirror") centre()
                    world.load(next)
                    message = ""
                }
                state = next
                epoch = withFrameNanos { it }
                world.apply(next)
                if (next.beat != old.beat) {
                    when (next.beat) {
                        Beat.VILLAGE -> {
                            // The reader finishes both page 12 captions before entry.
                            // Only the standalone workshop still needs the opening line.
                            if (book == null) say(0)
                            fx("bell", 1.28f, -.55f)
                        }
                        Beat.MAIL -> { fx("whistle"); say(1) }
                        Beat.LETTER -> say(2)
                        Beat.RECIPE -> say(3)
                        Beat.CRYSTAL -> say(4)
                        Beat.SNOW -> { delay(1150); say(5) }
                        Beat.STREET -> fx("bell", .81f, .55f)
                        else -> Unit
                    }
                }
                if (next.beat == Beat.LETTER) voice?.join()
                if (next.beat == Beat.CRYSTAL || next.beat == Beat.HAND && !next.seenStar) delay(820)
                Log.i(TAG, "Cloud ${next.beat} action=$id bowl=${next.bowl.size} worn=${next.worn.size}")
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { fail(e) }
            finally { busy = false }
        }
        return true
    }
}

internal class WorkshopVisit(
    val quiet: Boolean, val reader: BookReader, val recording: (String) -> String?,
    val outfit: Outfit, val finish: (String?, Boolean, Outfit) -> Unit
) {
    // The interactive stage has six fixed events. Additional narration is
    // played on the story pages, without changing which event reads the wish.
    private val byEvent = reader.pages.filter { it.spread == "cloud" }.flatMap { it.cues }
        .filter { it.extraId == null }.associateBy { it.sourceStart }
    val cues = listOf(780,13350,23800,36000,65830,84440).map { byEvent[it] }
}

@Composable
internal fun WorkshopStage(visit: WorkshopVisit? = null) {
    val context = LocalContext.current
    val navigator = LocalSpatialNavigator.current
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    var retry by remember { mutableIntStateOf(0) }
    key(retry) {
        val scope = rememberCoroutineScope()
        val director = remember { Director(scope, context, visit) }
        val world = director.world
        fun finishVisit() {
            visit?.finish?.invoke(director.state.pattern.takeIf {
                director.state.beat == Beat.STREET
            }, director.muted, director.state.outfit)
        }
        if (visit != null) DisposableEffect(director) {
            visit.reader.stageControls = { WorkshopControls(director, { retry++ }, ::finishVisit) }
            onDispose { visit.reader.stageControls = null }
        }
        DisposableEffect(lifecycle, director) {
            val observer = LifecycleEventObserver { _, _ ->
                director.resumed = lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)
                if (!director.resumed) director.audio.pool.autoPause()
                else if (!director.muted) director.audio.pool.autoResume()
            }
            lifecycle.addObserver(observer)
            onDispose {
                lifecycle.removeObserver(observer)
                director.disposed = true
                director.tracking.stop()
                director.audio.pool.release()
                world.base.destroy()
            }
        }
        SpatialView(modifier = Modifier.fillMaxSize()
            .pointerInput(director) {
                detectSpatialScaleGesture(context, targetedToEntity = TargetEntity.any()) {
                    if (director.state.beat == Beat.OPEN && it.scaleValue > 1.12f) director.press("open")
                }
            }
            .pointerInput(director) {
                var target: String? = null
                var start = Vector3.ZERO
                var delta = Vector3.ZERO
                detectSpatialPointerEvent(context, targetedToEntity = TargetEntity.any()) { pointers ->
                    val p = pointers.singleOrNull()
                    if (p == null || director.busy) target = null
                    else if (p.isDownEvent()) {
                        target = world.hits.entries.firstOrNull { it.value == p.targetedEntity }?.key
                        start = world.space.point(p)
                        delta = Vector3.ZERO
                    } else if (p.isUpEvent()) {
                        val action = target ?: world.hits.entries.firstOrNull { it.key in clothes && it.value == p.targetedEntity }?.key
                        target = null
                        if (action == "tear") {
                            val length = hypot(delta.x, delta.y)
                            if (length > .012f) {
                                val angle = ((atan2(delta.y,delta.x) + PI) * 4 / PI).toInt() % 8
                                director.press("cut" + (angle + 8 * (length / .075f).toInt().coerceIn(0,2)))
                            } else director.more = true
                        } else if (action != null) director.press(action)
                    } else if (p.pressed && target != null) delta = world.space.point(p) - start
                    false
                }
            },
            attachments = {
                AttachmentPanel(id = "cloudControls") {
                    if (director.state.beat == Beat.LETTER && !director.failed) {
                        WishPaper(if (visit == null) lines[2] else visit.cues[2]?.text.orEmpty()) { director.press("clip") }
                    } else if (visit != null) {
                        Box(Modifier.size(2.dp))
                        if (director.state.beat == Beat.TEAR) {
                            Glass { Text(director.state.hint,style=PicoTheme.typography.bodyMedium) }
                        }
                    } else WorkshopControls(director, { retry++ }) { scope.launch { navigator.closeStage() } }
                }
                if (visit != null) AttachmentPanel(id = "cloudVoice") {
                    VerticalCaption(if (director.muted || director.captionOnly) director.speaking else null)
                }
            },
            initial = { content, panels ->
                world.space = content
                content.addEntity(world.base)
                director.panel = checkNotNull(panels.entity("cloudControls"))
                world.hudParent.addChild(director.panel)
                director.panel.scale(.98f)
                if (visit != null) panels.entity("cloudVoice")?.let {
                    director.captions = it
                    world.hudParent.addChild(it)
                    it.scale(.95f)
                }
                for ((id, label) in world.labels) {
                    val owner = world.focus.child()
                    owner.enabled = false
                    world.hits[id] = owner
                    owner.components.set(AccessibilityComponent(label = label).apply { isAccessibilityElement = true })
                    owner.target(world.size(id))
                    content.setAccessibilityActions(owner, "cloud.$id") {
                        onClick(label = label) {
                            if (id == "tear" && director.state.beat == Beat.TEAR) {
                                director.more = true
                                true
                            } else director.press(id)
                        }
                    }
                }
                scope.launch { director.run() }
            }
        )
    }
}

@Composable
private fun WorkshopControls(d: Director, retry: () -> Unit, close: () -> Unit) {
    val s = d.state
    val actions = when (s.beat) {
        Beat.PAGE -> mapOf("go" to "确认 · 抵达极地雪村")
        Beat.VILLAGE -> mapOf("lodge" to "进小屋")
        Beat.MAIL -> if (s.branch.isNotEmpty()) mapOf("putBack" to "放回", "wish" to "再往下抽") else mapOf("wish" to "读卷边白信")
        Beat.LETTER -> mapOf("clip" to "夹好信")
        Beat.RECIPE -> ingredients
        Beat.CRYSTAL -> mapOf("fold" to "折成三角")
        Beat.TEAR -> cuts
        Beat.OPEN -> mapOf("open" to "展开")
        Beat.SNOW -> mapOf("again" to "再做一张", "mirror" to "去镜前")
        Beat.DRESS -> if (s.worn.size == clothes.size) mapOf("raise" to "举起手") else mapOf("dressAll" to "一键穿齐")
        Beat.HAND -> if (s.seenStar) mapOf("turn" to "再翻转", "leave" to "出发") else mapOf("turn" to "翻转手掌")
        Beat.STREET -> mapOf("replay" to "再读一次")
    }
    val choices = when (s.beat) {
        Beat.DRESS -> clothes
        Beat.MAIL -> WorkshopState.stacks.associateWith { "第${it.last().digitToInt()+1}堆" }
        else -> emptyMap()
    }
    Glass {
        Text(d.message.ifBlank { if (d.book != null) s.hint else d.speaking?.text ?: s.hint }, style = PicoTheme.typography.titleMedium)
        if (d.failed) {
            Row {
                Button(onClick = retry) { Text("重试") }
                Button(onClick = close) { Text(if (d.book != null) "回到书页" else "退出") }
            }
        } else {
            if (s.beat == Beat.DRESS) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    for ((part,colors) in finishes) {
                        Button(onClick = { d.press("style:$part") }, enabled = !d.busy) {
                            Text("${clothes[part]} · ${colors[s.outfit.selection(part)]} ›")
                        }
                    }
                }
            }
            if (d.more || s.beat == Beat.DRESS) {
                choices.entries.chunked(4).forEach { group ->
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        group.forEach { (key,label) ->
                            Button(onClick = { d.press(key) }, enabled = !d.busy,
                                modifier = Modifier.size(width=122.dp,height=60.dp)) {
                                Text(if (key in s.worn) "✓ $label" else label)
                            }
                        }
                    }
                }
            }
            if (d.more) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { d.centre() }, enabled = !d.busy) { Text("回正") }
                    Button(onClick = {
                        d.muted = !d.muted
                        if (d.muted) {
                            d.captionOnly = true
                            d.audio.pool.autoPause()
                        }
                    }) { Text(if (d.muted) "开启声音" else "静音") }
                    Button(onClick = close) { Text(if (d.book != null) "回到书页" else "退出") }
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                for ((key,label) in actions) {
                    Button(onClick = { d.press(key) }, enabled = !d.busy) {
                        Text(if (key in s.bowl) "取回$label" else label)
                    }
                }
                Button(onClick = { d.more = !d.more }) { Text(if (d.more) "收起" else if (choices.isEmpty() || s.beat == Beat.DRESS) "更多" else "选取") }
                if (s.beat == Beat.STREET) Button(onClick = close) { Text(if (d.book != null) "去四楼窗外" else "合书") }
            }
        }
    }
}
