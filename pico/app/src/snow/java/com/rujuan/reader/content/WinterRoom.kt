package com.rujuan.reader.content

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.DirectionalLightComponent
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Vector3
import kotlinx.coroutines.*
import kotlin.math.*

private fun Entity.indexed(): Map<String,Entity> {
    val found = mutableMapOf<String,Entity>()
    fun collect(item: Entity) {
        found[item.getName().orEmpty()] = item
        item.getChildren().forEach(::collect)
    }
    collect(this)
    return found
}

/** The mixed stage uses the letter's fixed room pose. Snow and the fir can
 * extend outside the reader volume without sampling the passthrough image. */
internal class WinterRoom(private val reader: BookReader) {
    private var room: Entity? = null
    private var nodes = emptyMap<String,Entity>()
    private var active = false
    private var time = 0f
    private var bands = emptyList<Entity>()
    private var crystals = emptyMap<String,Entity>()
    private var cardSnow: Entity? = null
    suspend fun load() {
        if (room != null) return
        val stage = checkNotNull(reader.valley.stage)
        val host = Entity.loadSuspend("asset://${PREFIX}winter.glb")
        try {
            currentCoroutineContext().ensureActive()
            host.enabled = false
            nodes = host.indexed()
            bands = List(20) { nodes.getValue("Drift_$it") }
            // The stage composites behind the reader. Put just the two cutouts
            // in the same volume as the card, in front of the printed word.
            val patterns = Entity.loadSuspend("asset://workshop/props.glb")
            cardSnow = patterns
            currentCoroutineContext().ensureActive()
            crystals = patterns.indexed().filterKeys { it.startsWith("FX_") }.mapKeys { it.key.removePrefix("FX_") }
            crystals.values.forEach { it.enabled = false }
            patterns.transform.position = Vector3(0f,0f,.27f)
            check(reader.volumeRoot.addChild(patterns))
            host.child().apply {
                components.set(DirectionalLightComponent(Color4(1f,.91f,.78f,1f),780f,false))
                transform.setEulerAngles(EulerAngles(-36f,-28f,0f))
            }
            check(stage.addChild(host))
            room = host
        } catch (e: Throwable) {
            cardSnow?.destroy()
            cardSnow = null
            host.destroy()
            throw e
        }
    }
    private var pullMs = 0
    fun drag(progress: Float) { pullMs = (progress.coerceIn(0f,1f)*1800).toInt() }
    fun releaseDrag() = pullMs.also { pullMs = 0 }

    fun draw(delta: Float, clock: SnowTimeline, pose: Pose, delivered: String) {
        val host = room ?: return
        val bonus = clock.id=="tree-extra"
        if (!bonus && !clock.snowing) return
        if (!active) {
            host.transform.setPosition(pose.position).setQuaternion(pose.orientation)
            active = true
            host.enabled = true
            Log.i(TAG,"Room snow at ${pose.position}")
        }
        time += delta
        fun drift(key: String, start: Float, duration: Float, direction: Float) {
            val flake = crystals[key] ?: return
            val f = (time-start)/duration
            flake.enabled = f in 0f..1f
            if (!flake.enabled) return
            val reveal = smooth(f/.08f)*(1f-smooth((f-.82f)/.18f))
            val arc = sin(PI.toFloat()*f)
            flake.scale(.27f*reveal)
            val sweep = smooth(f/.66f)
            flake.transform.setPosition(Vector3(-.018f+direction*(.305f*sweep+.03f*arc),
                .103f+.043f*arc-.47f*f*f, .018f+.119f*arc+.071f*f))
                .setEulerAngles(EulerAngles(8f*arc, 12f*direction*arc, direction*245f*f))
        }
        drift(delivered.ifBlank { "pine" },0f,5.4f,1f)
        drift("pine0",1.85f,5.2f,-1f)
        for ((k,band) in bands.withIndex()) {
            val t = (time/(5.7f + k%7*.58f) + k*.383f)%1
            band.enabled = time > 2.75f + k*.127f
            band.transform.position = Vector3(.14f*sin(time*.86f+k),1.83f-3.82f*t,.036f*cos(k+time*.32f))
        }
        val tree = nodes.getValue("Unfold")
        val pulled = bonus || pullMs > 0
        tree.enabled = pulled
        if (!pulled) return
        val seconds = (if (bonus) clock.ms else WaitFor.TREE.at + pullMs)*.001f
        val g = smooth((seconds-1f)/4.04f)
        val height = max(.028f,g*(1f+.047f*sin(10f*g)*(1f-g)))
        // Start on the sketch in the bottom-right corner, then move out of
        // the paper before opening the lower boughs alongside the card.
        tree.transform.setPosition(Vector3(.12f+.743f*g,-.24f-.495f*g,.012f+.16f*sin(g*PI.toFloat())-.50f*g))
            .setScaleVector(Vector3(.058f+.622f*g,.058f+.622f*height,.058f+.622f*g))
        val rock = smooth(1f-abs(seconds-6.73f)/.35f) - smooth(1f-abs(seconds-7.75f)/.36f)
        val fit = smooth((seconds-8.41f)/.75f)
        nodes.getValue("Boughs").transform.setEulerAngles(EulerAngles(0f,-12f,1.2f*(fit-1)+rock*3f+.16f*sin(time)))
        nodes.getValue("Wedge").apply {
            enabled = seconds>=8.4f
            transform.setPosition(Vector3(.18f*(1-fit),0f,.089f*(1-fit)))
                .setEulerAngles(EulerAngles(0f,80f*(1-fit),0f))
        }
        val on = seconds>=9.53f
        nodes.getValue("Lanterns").enabled = on
        if (on) {
            nodes["Stardust"]?.transform?.setPosition(Vector3(0f,.018f*sin(time*1.7f),0f))
                ?.setEulerAngles(EulerAngles(0f,time*12f,0f))
        }
        nodes.getValue("Lit").enabled = on
        nodes.getValue("Tin").enabled = !on
    }
    fun hideTree() { nodes["Unfold"]?.enabled = false }
    fun clear() {
        pullMs = 0
        room?.destroy()
        room = null
        cardSnow?.destroy()
        cardSnow = null
        bands = emptyList()
        crystals = emptyMap()
        nodes = emptyMap()
        active = false
        time = 0f
    }
}

/** Reuse the exact template chosen on the workbench, including all 24 torn edges. */
internal fun snowOptions(craft: String) = listOf(craft,"pine","moon","six").distinct().take(3)

internal class PaperProps {
    private var props: Entity? = null
    private var pocket: Entity? = null
    private fun tuck(t: Float, pattern: String) {
        // The flake drifts between the paper layers and stays out of sight.
        val slide = smooth((t-24.56f)/.72f)*(1f-smooth((t-27.68f)/.92f))
        val settle = smooth((t-25.21f)/1.77f)
        val y = -.176f + .102f*slide
        pocket?.apply {
            enabled = slide > .001f
            transform.setPosition(Vector3(.033f,y,.111f))
            scale(.8f)
        }
        show(pattern.ifBlank { "pine" },.033f+.006f*sin(PI.toFloat()*settle),
            -.026f-.06f*settle, .051f+.06f*smooth((t-24.56f)/.58f),
            .111f*(1f-smooth((settle-.58f)/.42f)),180f+56f*settle)
    }
    private var nodes = emptyMap<String,Entity>()
    private var visible = mutableSetOf<String>()
    suspend fun load(parent: Entity) {
        if (props != null) return
        val volume = Entity.loadSuspend("asset://${PREFIX}keepsake.glb")
        try {
            currentCoroutineContext().ensureActive()
            volume.enabled = false
            val facing = parent.child()
            facing.transform.setPosition(Vector3(0f,.162f,0f)).setEulerAngles(EulerAngles(-10f,0f,0f))
            check(facing.addChild(volume))
            pocket = volume
        } catch (e: Throwable) { volume.destroy(); throw e }
        val model = Entity.loadSuspend("asset://workshop/props.glb")
        try {
            currentCoroutineContext().ensureActive()
            nodes = model.indexed().filterKeys { it.startsWith("FX_") }.mapKeys { it.key.removePrefix("FX_") }
            nodes.values.forEach { it.enabled = false }
            model.transform.setPosition(Vector3(0f,.162f,0f)).setEulerAngles(EulerAngles(-10f,0f,0f))
            check(parent.addChild(model))
            props = model
        } catch (e: Throwable) { model.destroy(); throw e }
    }
    private fun show(key: String, x: Float,y: Float,z: Float,size: Float,roll: Float=0f) {
        val item = nodes[key] ?: return
        if (size<.001f) return
        visible.add(key)
        item.enabled = true
        item.scale(size)
        item.transform.setPosition(Vector3(x,y,z)).setEulerAngles(EulerAngles(0f,0f,roll))
    }
    fun clear() {
        visible.forEach { nodes[it]?.enabled = false }
        visible.clear()
        pocket?.enabled = false
    }
    fun draw(clock: SnowTimeline,clip: SnowMotion,craft: String,delivered: String,rhythm: List<Float>) {
        if (props == null) return
        clear()
        val t=clock.ms*.001f
        fun ease(a: Float,b: Float) = smooth((t-a)/(b-a))
        fun pulse(t:Float) = rhythm.maxOf { smooth(1f-abs(t-it)/.22f) }
        when(clock.id) {
            "sock" -> if (t>19.94f && t<21.87f) {
                val f=ease(20f,21.55f)
                show("letter",.041f-.161f*f,-.073f+.124f*f+.041f*sin(f*3.14f),.082f-.141f*f,
                    (.185f-.12f*f)*(1-ease(21.5f,21.87f)),7f+f*19)
            }
            "post" -> {
                if (t>=24.56f) {
                    clip.parts["S46_snow"]?.enabled=false
                    if (t < 28.61f) tuck(t,delivered)
                    return
                }
                val beat = pulse(t-1)
                if (beat>0) show("lamp",-.058f,.052f,.04f,.6f*beat)
                if (t in 20.3f..28.65f) {
                    val f=ease(22.1f,24.56f)
                    val scale=if (clip.deviceHandoff) (if (t>=22.1f) 1f else 0f) else ease(20.47f,21.79f)
                    if (scale>0) {
                        clip.parts["S46_snow"]?.enabled=false
                        val startX=if (clip.deviceHandoff) .019f else .093f
                        val startY=if (clip.deviceHandoff) -.034f else -.022f
                        show(delivered.ifBlank { "pine" },startX+(.033f-startX)*f,
                            startY+.012f*sin(f*3.14f)+(-.026f-startY)*f,.064f-.013f*f,.111f*scale,180*f)
                    }
                }
            }
            "seal" -> if (t in 6f..9.3f) {
                show("lamp",-.05f,-.095f,.081f,(.32f+.10f*cos(6*t))*ease(6f,6.5f)*(1-ease(9f,9.3f)))
            }
            "window" -> {
                if (clock.waiting == WaitFor.KNOCK && clock.taps.isNotEmpty()) {
                    val age=(clock.held-clock.taps.last())*.001f
                    show("lamp",-.038f,.008f,.048f,.52f*(1-smooth(age/.29f)))
                }
                if (t in 67.8f..72.19f && clock.choice.isEmpty()) {
                    val f=if (clock.waiting == WaitFor.SLOW) 1f else ease(67.8f,69f)
                    if (f>.45f) clip.parts["S61_snow"]?.enabled=false
                    for ((i,key) in snowOptions(craft).withIndex()) {
                        val time=t+clock.held*.001f
                        show(key,SnowRow.x(i),SnowRow.y+.004f*sin(i+time),.095f,.10f*f,time*8f+i*20f)
                    }
                }
                if (clock.choice.isNotEmpty() && t>=71.8f) {
                    clip.parts["S61_snow"]?.enabled=false
                    val f=ease(72.4f,76.35f)
                    val start = SnowRow.x(snowOptions(craft).indexOf(clock.choice))
                    // The choice starts above the book and settles above the
                    // lifted palm, in PaperProps space (not screen space).
                    val palm = clip.windowMeeting
                    val endX = if (palm) -.003f else -.038f
                    val endY = if (palm) -.020f else -.0184f
                    val endZ = if (palm) -.010f else .053f
                    show(clock.choice,start*(1-f)+endX*f,SnowRow.y*(1-f)+endY*f+.013f*sin(f*3.14f),.095f*(1-f)+endZ*f,
                        .10f*(1-.208f*f)*(1-ease(77.7f,78.9f)),35+180*f)
                }
            }
        }
    }
}
