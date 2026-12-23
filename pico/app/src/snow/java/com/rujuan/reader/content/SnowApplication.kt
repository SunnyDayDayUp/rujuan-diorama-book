package com.rujuan.reader.content

import android.app.Application
import android.content.Context
import android.util.Log
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.unit.dp
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.math.*
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.dsl.launch
import com.rujuan.reader.ReadingSession
import com.rujuan.reader.readerApp
import kotlinx.coroutines.*
import org.json.JSONObject
import kotlin.math.*

class SnowApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        launch { readerApp(this, ReadingSession(::SnowStory, "window-snow")) }
    }
}

private data class Shot(val start: Int, val title: String)

internal class SnowStory(
    val reader: BookReader, val session: ReadingSession, val scope: CoroutineScope, context: Context
) : StoryPlayback {
    private val assets = context.assets
    private fun json(path: String) = assets.open(PREFIX+path).bufferedReader().use { JSONObject(it.readText()) }
    private val branches = json("narration/branches.json")
    private val shots = json("book.json").getJSONArray("pages").let { pages ->
        List(pages.length()) { number ->
            val records = pages.getJSONObject(number).getJSONArray("cuts")
            List(records.length()) { i ->
                val c = records.getJSONObject(i)
                Shot(c.getInt("start")*1000,c.getString("title").substringAfter(" · "))
            }
        }
    }
    private val prefs = context.getSharedPreferences("snow-letter",Context.MODE_PRIVATE)
    private val voice = reader.narration
    private var resumed = true
    private var playing: Job? = null
    private var pageModel: Entity? = null
    private var tree: Entity? = null
    private var switch: Job? = null
    private var waiting by mutableStateOf<WaitFor?>(null)
    private var paused by mutableStateOf(false)
    private var done by mutableStateOf(false)
    private var shot by mutableIntStateOf(0)
    private var count by mutableIntStateOf(0)
    private var extra by mutableStateOf(false)
    private var notice by mutableStateOf("")
    private var crafted = "pine"
    private var delivered = prefs.getString("snow","") ?: ""
    private fun rhythm(): List<Float> {
        val a = prefs.getInt("first",280)*.001f
        val b = prefs.getInt("second",740)*.001f
        return listOf(0f,a,a+b)
    }
    private val room = WinterRoom(reader)
    private val paper = PaperProps()
    private var load: Job? = null
    private lateinit var page: Page
    private lateinit var clock: SnowTimeline
    private lateinit var motion: SnowMotion
    private val light = reader.origin.child().apply {
        components.set(DirectionalLightComponent(Color4(1f,.83f,.67f,1f),840f,false))
        transform.setEulerAngles(EulerAngles(-32f,-24f,0f))
    }
    private val lamp = reader.spread.child().apply {
        components.set(PointLightComponent(Color4(1f,.77f,.55f,1f),44f,1.1f))
        transform.position = Vector3(-.26f,.37f,.31f)
    }
    private val edge = reader.spread.child().apply {
        components.set(PointLightComponent(Color4(.59f,.73f,1f,1f),32f,1.13f))
        transform.position = Vector3(.31f,.35f,.17f)
    }
    init {
        voice.toggle()
        reader.spread.transform.position = Vector3(0f,-.105f,0f)
    }

    override fun resumed(value: Boolean) {
        resumed = value
        voice.setResumed(value && !paused && !reader.adjusting)
    }
    override fun adjusting(value: Boolean) = voice.setResumed(resumed && !paused && !value)
    override fun enter(page: Page, model: Entity) {
        this.page = page
        pageModel = model
        motion = SnowMotion(assets,page.id,model)
        load = scope.launch {
            try {
                paper.load(reader.spread)
                if (page.id == "reply") room.load()
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { Log.e(TAG,"Extra scenery failed",e) }
        }
        start()
    }
    private fun start() {
        playing?.cancel()
        paused = false
        done = false
        count = 0
        shot = 0
        waiting = null
        notice = ""
        voice.stop()
        voice.setResumed(resumed)
        val list = shots[reader.index]
        clock = if (extra) SnowTimeline("tree-extra",12000) else
            SnowTimeline(page.id,page.seconds*1000)
        val rhythm = rhythm()
        paper.clear()
        playing = scope.launch {
            var last = withFrameNanos { it }
            var carry = 0L
            while (isActive) {
                val now = withFrameNanos { it }
                val ns = (now-last).coerceIn(0,160_000_000L)+carry
                last = now
                carry = ns%1_000_000
                if (!resumed || paused || reader.adjusting || session.immersive != null) continue
                if (page.id == "reply") room.draw(ns*1e-9f,clock)
                if (!done) {
                    clock.advance((ns/1_000_000).toInt())
                    if (waiting != clock.waiting) {
                        waiting = clock.waiting
                        waiting?.let { Log.i(TAG,"Waiting ${page.id} $it") }
                    }
                    motion.draw(clock.poseMs)
                    paper.draw(clock,motion,crafted,delivered,rhythm)
                    if (!extra) {
                        val current = list.indexOfLast { it.start <= clock.poseMs }.coerceAtLeast(0)
                        if (current != shot) {
                            shot = current
                            Log.i(TAG,"Scene ${page.id} ${list[current].title}")
                        }
                        line()
                    }
                    if (clock.complete) {
                        done = true
                        voice.stop()
                        Log.i(TAG,"Finished ${clock.id}")
                    }
                }
            }
        }
    }

    private fun line() {
        val c = page.cues.lastOrNull { clock.ms in it.start until it.end }
        val branch = when (c?.text) {
            "没事。我也帮你保密。" -> clock.answer
            "这片像棵小树。" -> when (clock.choice) {
                "pine","" -> ""
                "moon","six" -> clock.choice
                else -> "own"
            }
            else -> ""
        }
        val phrase = if (branch.isEmpty()) c else c?.copy(text=branches.getString(branch))
        if (phrase == voice.cue) return
        val stem = branch.ifBlank { page.id+"-"+c?.start }
        voice.phrase(phrase,"${PREFIX}narration/$stem.wav", clock.ms-(c?.start ?: 0))
    }

    private fun visit() {
        voice.stop()
        reader.stageMode(true)
        val visit = WorkshopVisit(voice.muted, reader) { pattern, silent ->
            if (voice.muted != silent) voice.toggle()
            session.immersive = null
            reader.stageMode(false)
            if (pattern != null) {
                crafted = pattern
                reader.go(5)
            }
        }
        session.immersive = { WorkshopStage(visit) }
    }
    private fun action(gate: WaitFor, value: String = "") {
        if (reader.busy || reader.adjusting || gate != clock.waiting || session.immersive != null) return
        if (gate == WaitFor.VILLAGE && value != "watch") {
            visit()
            return
        }
        if (!clock.accept(gate,value)) return
        if (gate == WaitFor.KNOCK) count = clock.taps.size
        if (gate == WaitFor.GIVE) {
            delivered = clock.choice
            prefs.edit().putString("snow",delivered)
                .putInt("first",clock.taps[1]-clock.taps[0])
                .putInt("second",clock.taps[2]-clock.taps[1]).apply()
        }
        waiting = clock.waiting
        Log.i(TAG,"Action $gate $value taps=$count")
    }

    override fun drag(from: Vector3, to: Vector3): Boolean {
        val gate = waiting ?: return false
        val p = reader.pointInSpread(from)
        val delta = reader.pointInSpread(to) - p
        val valid = when (gate) {
            WaitFor.ERASE -> abs(p.x)<.1f && abs(p.y-.08f)<.062f && abs(delta.x)>.016f
            WaitFor.SOCK -> abs(p.x)<.12f && delta.x<-.055f && delta.y>.038f
            WaitFor.TREE -> abs(p.x-.07f)<.09f && (delta.z>.02f || delta.y>.03f)
            WaitFor.GIVE -> abs(p.x)<.07f && delta.x<-.019f
            WaitFor.TURN -> abs(p.x)<.12f && (abs(delta.y)>.019f || delta.z>.02f)
            WaitFor.MAIL -> abs(p.x-.077f)<.086f && delta.x>.012f
            else -> false
        }
        if (valid) action(gate)
        return valid
    }
    override fun touch(position: Vector3) {
        val gate = waiting ?: return
        val local = reader.pointInSpread(position)
        val p = EulerAngles(10f,0f,0f).toQuat().rotateVector(local - Vector3(0f,.162f,0f))
        val near = { x: Float, y: Float, a: Float, b: Float -> abs(p.x-x)<a && abs(p.y-y)<b }
        val accept = when (gate) {
            WaitFor.CAT -> near(-.135f,0f,.069f,.072f)
            WaitFor.SEAL -> near(-.016f,-.083f,.052f,.047f)
            WaitFor.WORD -> near(.004f,.014f,.089f,.031f)
            WaitFor.LETTER -> near(-.11f,-.088f,.083f,.062f)
            WaitFor.MAIL -> near(.082f,.02f,.086f,.083f)
            WaitFor.WEDGE -> near(-.02f,-.092f,.088f,.062f)
            WaitFor.REPLY -> { if (near(0f,-.035f,.066f,.052f)) action(gate,"touch"); false }
            WaitFor.PICK -> {
                val options = snowOptions(crafted)
                if (abs(p.y-.043f)<.061f) action(gate,options[(p.x/.039f+1).roundToInt().coerceIn(0,2)])
                false
            }
            WaitFor.GIVE -> near(-.04f,-.028f,.057f,.057f)
            WaitFor.RECEIVE -> near(.062f,-.025f,.078f,.061f)
            else -> abs(p.x)<.24f && abs(p.y)<.18f
        }
        if (accept) action(gate)
    }

    private fun bonus() {
        if (!done || switch?.isActive == true) return
        notice = "正在展开树枝…"
        switch = scope.launch {
            var loaded: Entity? = null
            try {
                val model = Entity.loadSuspend("asset://${PREFIX}tree-extra.glb")
                loaded = model
                ensureActive()
                val clip = SnowMotion(assets,"tree-extra",model)
                reader.spread.addChild(model)
                pageModel?.enabled = false
                extra = true
                tree = model
                loaded = null
                motion = clip
                start()
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                Log.e(TAG,"Tree failed",e)
                notice = "树枝没有展开，请重试"
            } finally { loaded?.destroy() }
        }
    }

    private fun putAway() {
        val original = pageModel ?: return
        playing?.cancel()
        tree?.destroy()
        tree = null
        extra = false
        original.enabled = true
        motion = SnowMotion(assets,"reply",original)
        start()
        clock.advance(3960)
        clock.accept(WaitFor.TURN)
        clock.advance(27400)
        clock.accept(WaitFor.WORD)
        clock.advance(45000)
        motion.draw(clock.ms)
        room.hideTree()
    }

    override fun replay() {
        val model = pageModel ?: return
        leave()
        model.enabled = true
        enter(page,model)
    }
    override fun leave() {
        stopScene()
        paper.clear()
        reader.stageMode(false)
        voice.stop()
        tree?.destroy()
        tree = null
        extra = false
        pageModel = null
        waiting = null
        paused = false
        done = false
        notice = ""
    }
    private fun stopScene() {
        playing?.cancel()
        switch?.cancel()
        load?.cancel()
        room.clear()
        session.immersive = null
    }

    // The volume and toolbar may already have been detached by SpatialView.
    // The reader owns their subtree. Only release our jobs and stage entities.
    override fun dispose() = stopScene()

    @Composable override fun Controls() {
        val i = reader.index
        if (i < 0) {
            Button(onClick = { reader.open() }) { Text("翻开《一扇窗的雪》") }
            return
        }
        val gate = waiting
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp),verticalAlignment=Alignment.CenterVertically) {
            when {
                notice.isNotEmpty() -> {
                    Text(notice)
                    if (switch?.isActive != true) Button(onClick=::bonus) { Text("重试") }
                }
                gate == WaitFor.REPLY -> {
                    listOf("nod" to "点头","shake" to "摇头","touch" to "碰掌","" to "保密").forEach { (key,label) ->
                        Button(onClick={ action(gate,key) }) { Text(label) }
                    }
                }
                gate == WaitFor.PICK -> {
                    Text("挑一片雪")
                    snowOptions(crafted).forEach { key ->
                        Button(onClick={ action(gate,key) }) { Text(cuts[key] ?: "我的纸样") }
                    }
                }
                gate != null -> {
                    Button(onClick={ action(gate) }) {
                        Text(when(gate) {
                            WaitFor.KNOCK -> "敲窗　$count / 3"
                            WaitFor.WORD -> "点「最喜欢的东西」"
                            else -> gate.text
                        })
                    }
                    if (gate == WaitFor.VILLAGE) Button(onClick={ action(gate,"watch") }) { Text("看微缩演示") }
                }
                done && i == 6 && !extra -> {
                    Text("收到了。")
                    Button(onClick=::bonus) { Text("把歪树拉出来") }
                }
                done && extra -> {
                    Text("那一年，我们俩都收到了圣诞礼物。")
                    Button(onClick=::putAway) { Text("收回树") }
                }
                done -> Button(onClick={ reader.go(i+1) }) { Text("翻到下一页") }
                else -> {
                    Text(if (extra) "封底 · 歪树" else shots[i][shot].title,style=PicoTheme.typography.bodyMedium)
                    Button(onClick={
                        paused = !paused
                        voice.setResumed(!paused && resumed)
                    }) { Text(if (paused) "继续" else "暂停") }
                }
            }
        }
    }
}
