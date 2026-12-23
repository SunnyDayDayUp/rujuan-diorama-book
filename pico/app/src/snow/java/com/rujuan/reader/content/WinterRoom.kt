package com.rujuan.reader.content

import android.util.Log
import com.pico.spatial.core.ecs.Entity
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

/** A separate mixed-stage set. Snow can cross the volume boundary and the fir
 * grows on the right of the book. No access to the passthrough image is needed. */
internal class WinterRoom(private val reader: BookReader) {
    private var room: Entity? = null
    private var nodes = emptyMap<String,Entity>()
    private var active = false
    private var time = 0f
    private var bands = emptyList<Entity>()
    suspend fun load() {
        if (room != null) return
        val stage = checkNotNull(reader.valley.stage)
        val host = Entity.loadSuspend("asset://${PREFIX}winter.glb")
        try {
            currentCoroutineContext().ensureActive()
            host.enabled = false
            nodes = host.indexed()
            bands = List(20) { nodes.getValue("Drift_$it") }
            check(stage.addChild(host))
            room = host
        } catch (e: Throwable) { host.destroy(); throw e }
    }
    fun draw(delta: Float, clock: SnowTimeline) {
        val host = room ?: return
        val bonus = clock.id=="tree-extra"
        if (!bonus && (!clock.snowing || clock.ms < 28450)) return
        if (!active) {
            val pose = reader.origin.poseIn(checkNotNull(reader.valley.stage))
            host.transform.setPosition(pose.position).setQuaternion(pose.orientation)
            active = true
            host.enabled = true
            Log.i(TAG,"Room snow at ${pose.position}")
        }
        time += delta
        for ((k,band) in bands.withIndex()) {
            val t = (time/(5.7f + k%7*.58f) + k*.383f)%1
            band.enabled = time > k*.127f
            band.transform.position = Vector3(.14f*sin(time*.86f+k),1.83f-3.82f*t,.036f*cos(k+time*.32f))
        }
        val tree = nodes.getValue("Unfold")
        val pulled = bonus && clock.ms > 1000
        tree.enabled = pulled
        if (!pulled) return
        val seconds = clock.ms*.001f
        val g = smooth((seconds-1f)/4.04f)
        val height = max(.028f,g*(1f+.047f*sin(10f*g)*(1f-g)))
        tree.transform.setPosition(Vector3(.12f+.969f*g,-.045f-.795f*g,-.31f*g))
            .setScaleVector(Vector3(.008f+.775f*g,.775f*height,.008f+.775f*g))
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
        nodes.getValue("Lit").enabled = on
        nodes.getValue("Tin").enabled = !on
    }
    fun hideTree() { nodes["Unfold"]?.enabled = false }
    fun clear() {
        room?.destroy()
        room = null
        bands = emptyList()
        nodes = emptyMap()
        active = false
        time = 0f
    }
}

/** Reuse the exact template chosen on the workbench, including all 24 torn edges. */
internal fun snowOptions(craft: String) = listOf(craft,"pine","moon","six").distinct().take(3)

internal class PaperProps {
    private var props: Entity? = null
    private var book: Entity? = null
    private var lid: Entity? = null
    private fun fold(t: Float, later: Boolean, pattern: String) {
        val start = if (later) 78.4f else 24.56f
        val phase = (t-start)/(if (later) 8.4f else 4.07f)
        if (phase !in 0f..1f) return
        val pop = smooth(phase/.18f)*(1-smooth((phase-.87f)/.13f))
        val close = smooth((phase-.31f)/.18f)
        val peek = smooth((phase-.64f)/.085f)*(1-smooth((phase-.764f)/.11f))
        val x = if (later) -.045f else .022f
        val y = -.18f + .102f*pop
        book?.apply {
            enabled = pop>.03f
            transform.setPosition(Vector3(x,y,.111f))
                .setEulerAngles(EulerAngles(-12f,-5f,5f))
            scale(.69f*pop)
        }
        lid?.transform?.setEulerAngles(EulerAngles(0f,-152f*(1-close)-64f*peek,0f))
        val f = smooth((phase-.04f)/.14f)
        val reveal = (1-close+.42f*peek).coerceIn(0f,1f)
        if (reveal>.01f) show(pattern.ifBlank { "pine" },x+.012f+.014f*f,-.021f-.057f*f,
            .124f+.009f*(1-f),.094f*reveal,148f*f)
    }
    private var nodes = emptyMap<String,Entity>()
    private var visible = mutableSetOf<String>()
    suspend fun load(parent: Entity) {
        if (props != null) return
        val volume = Entity.loadSuspend("asset://${PREFIX}keepsake.glb")
        try {
            currentCoroutineContext().ensureActive()
            volume.enabled = false
            val indices = volume.indexed()
            lid = indices.getValue("Page_lid")
            val facing = parent.child()
            facing.transform.setPosition(Vector3(0f,.162f,0f)).setEulerAngles(EulerAngles(-10f,0f,0f))
            check(facing.addChild(volume))
            book = volume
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
        book?.enabled = false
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
                    fold(t,false,delivered)
                    return
                }
                val beat = pulse(t-1)
                if (beat>0) show("lamp",-.058f,.052f,.04f,.6f*beat)
                if (t in 20.3f..28.65f) {
                    val f=ease(22.1f,24.56f)
                    val scale=ease(20.47f,21.79f)*(1-ease(28.3f,28.65f))
                    if (scale>0 && delivered!="") {
                        clip.parts["S46_snow"]?.enabled=false
                        show(delivered,.093f-.06f*f,-.022f+.012f*sin(f*3.14f)-.004f*f,.064f-.013f*f,.111f*scale,180*f)
                    }
                }
            }
            "seal" -> if (t in 6f..9.3f) {
                show("lamp",-.108f,-.084f,.081f,(.32f+.10f*cos(6*t))*ease(6f,6.5f)*(1-ease(9f,9.3f)))
            }
            "window" -> {
                if (t>=78.4f) {
                    clip.parts["S61_snow"]?.enabled=false
                    fold(t,true,clock.choice)
                    return
                }
                if (clock.waiting == WaitFor.KNOCK && clock.taps.isNotEmpty()) {
                    val age=(clock.held-clock.taps.last())*.001f
                    show("lamp",-.038f,.008f,.048f,.52f*(1-smooth(age/.29f)))
                }
                if (t in 67.8f..72.19f) {
                    val f=ease(67.8f,69f)*(1-ease(71.8f,72.19f))
                    for ((i,key) in snowOptions(craft).withIndex()) {
                        val time=t+clock.held*.001f
                        show(key,(i-1)*.039f-.004f,.042f+.004f*sin(i+time),.095f,.10f*f,time*8f+i*20f)
                    }
                }
                if (clock.choice.isNotEmpty() && t>=71.8f) {
                    clip.parts["S61_snow"]?.enabled=false
                    val f=ease(72.4f,76.35f)
                    show(clock.choice,.001f-.039f*f,-.01f+.013f*sin(f*3.14f)-.0084f*f,-.02f+.073f*f,
                        .12f*(1-.34f*f),35+180*f)
                }
            }
            "reply" -> if (clock.snowing) {
                val beat = pulse(t-27.5f)
                if (beat>0) show("lamp",.053f,.023f,.065f,.47f*beat)
                val f=ease(27.42f,34.45f)
                show(delivered.ifBlank { "pine" },.052f+.067f*f,.021f+.061f*sin(f*3.14f)-.082f*f,.068f+.065f*f,
                    .158f*ease(27.41f,27.85f)*(1-ease(33.83f,34.45f)),345*f)
                val h=ease(30.25f,35.5f)
                show("pine0",-.049f+.066f*h,.034f-.146f*h,.074f+.042f*h,
                    .12f*ease(30.23f,30.92f)*(1-ease(35.3f,36.44f)),720*h)
            }
        }
    }
}
