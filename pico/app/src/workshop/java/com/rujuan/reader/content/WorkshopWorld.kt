package com.rujuan.reader.content

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.AccessibilityComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.PointLightComponent
import com.pico.spatial.core.ecs.DirectionalLightComponent
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Vector3
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import org.json.JSONObject
import kotlin.math.*

/** The finish nodes share geometry, follow the original hand/head rig, and never
 * replace the animated parent that controls when a garment is put on. */
internal fun Entity.applyOutfit(outfit: Outfit) {
    val key = getName().orEmpty()
    if (key.startsWith("Dress_")) {
        val fields = key.split('_')
        enabled = fields[2].toInt() == outfit.selection(fields[1])
    } else getChildren().forEach { it.applyOutfit(outfit) }
}

/** Metres relative to a stationary, level eye. Only the small hint panel follows gaze. */
internal class WorkshopWorld(assets: AssetManager) {
    lateinit var space: SpatialCoordinateSpaceConverter
    val base = Entity()
    val hudParent = base.child()
    val anchor = base.child()
    private val stage = anchor.child()
    val focus = stage.child()
    private val wardrobe = stage.child().apply {
        transform.setPosition(Vector3(0f,0f,.40f)).setEulerAngles(EulerAngles(0f,-90f,0f))
    }
    val hits = mutableMapOf<String,Entity>()
    val labels = mapOf("go" to "确认抵达极地雪村", "lodge" to "进入透光小屋", "wish" to "读卷边白信",
        "clip" to "夹好白信", "fold" to "折起有冰纹的纸", "tear" to "选择撕纸花纹",
        "open" to "展开纸样", "turn" to "翻转手套", "mirror" to "去镜前", "raise" to "举起手套") +
        WorkshopState.stacks.associateWith { "抽第${it.last().digitToInt()+1}堆信" } + clothes + ingredients
    private val interiors = if ("sgs-room.glb" in assets.list("workshop").orEmpty())
        listOf("sgs-room", "mirror", "desk", "sky")
    else listOf("room", "furniture", "workbench", "mirror", "desk", "sky")
    private val layout = assets.open("workshop/layout.json").bufferedReader().use { JSONObject(it.readText()) }
    private var scene: Entity? = null
    private val cabin = mutableMapOf<String,Entity>()
    private var sky: Entity? = null
    private var veils = emptyMap<String,Entity>()
    private var ring: Entity? = null
    private var parts = emptyMap<String,Entity>()
    private var fx = emptyMap<String,Entity>()
    private var ready = false
    private var leaving = false
    private var shown = ""
    private val origins = mutableMapOf<String, Vector3>()
    private var started = false
    private val key = focus.child().apply {
        components.set(DirectionalLightComponent(Color4(1f,.83f,.64f,1f),1280f,false))
        transform.setEulerAngles(EulerAngles(-32f,-24f,0f))
    }
    private val warm = focus.child().apply {
        components.set(PointLightComponent(Color4(1f,.74f,.5f,1f),1320f,4.2f))
        transform.position = Vector3(-.37f,.52f,-.54f)
    }
    private val rim = focus.child().apply {
        components.set(PointLightComponent(Color4(.61f,.78f,1f,1f),680f,5f))
        transform.position = Vector3(.68f,.57f,-1.12f)
    }
    private var orientation = 0f

    fun face(degrees: Float) {
        // A cut to the right wall, with the table still to the left.
        val right = shown == "mirror" || shown == "star"
        val yaw = if (right) 90f else 0f
        stage.transform.setPosition(if (right) Vector3(-.40f,0f,0f) else Vector3.ZERO)
            .setEulerAngles(EulerAngles(0f,degrees + yaw,0f))
        focus.transform.setPosition(if (right) Vector3(0f,0f,.40f) else Vector3.ZERO)
            .setEulerAngles(EulerAngles(0f,-yaw,0f))
    }
    fun size(id: String) = when (id) {
        "lodge" -> Vector3(2.64f,2.66f,1.84f)
        "go" -> Vector3(.86f,.45f,.18f)
        "wish" -> Vector3(.39f,.17f,.20f)
        "clip" -> Vector3(.42f,.34f,.08f)
        "mirror" -> Vector3(.34f,.32f,.16f)
        "raise" -> Vector3(.5f,.78f,.16f)
        "turn" -> Vector3(.24f,.32f,.16f)
        in clothes -> Vector3(.49f,.249f,.255f)
        in ingredients -> Vector3(.277f,.232f,.184f)
        in WorkshopState.stacks -> Vector3(.257f,.14f,.167f)
        else -> Vector3(.32f,.27f,.09f)
    }
    private fun position(key: String): Vector3 = origins.getOrPut(key) {
        val v = layout.getJSONObject(shown).getJSONArray(key)
        Vector3(v.getDouble(0).toFloat(),v.getDouble(1).toFloat(),v.getDouble(2).toFloat())
    }
    private fun target(id: String, p: Vector3, value: String = "可选择") {
        val e = hits.getValue(id)
        e.transform.position = p
        e.components[AccessibilityComponent::class.java]?.value = value
        e.enabled = true
    }
    private suspend fun read(name: String, parent: Entity): Entity {
        val model = Entity.loadSuspend("asset://workshop/$name.glb")
        try {
            currentCoroutineContext().ensureActive()
            model.enabled = false
            check(parent.addChild(model))
            return model
        } catch (e: Exception) {
            model.destroy()
            throw e
        }
    }
    private fun nodes(model: Entity, prefix: String): Map<String,Entity> {
        val found = mutableMapOf<String,Entity>()
        fun visit(e: Entity) {
            val name = e.getName().orEmpty()
            if (name.startsWith(prefix)) found[name.removePrefix(prefix)] = e
            for (child in e.getChildren()) visit(child)
        }
        visit(model)
        return found
    }

    suspend fun load(s: WorkshopState) {
        val next = s.beat.set
        if (!started) {
            val props = read("props",focus)
            fx = nodes(props,"FX_")
            check("lamp7" in fx && "cut23" in fx) { "Missing interactive props: ${fx.keys}" }
            fx.values.forEach { it.enabled = false }
            props.enabled = true
            started = true
        }
        if (sky == null) {
            sky = read("clouds",stage).also { veils = nodes(it,"Veil_") }
        }
        if (ring == null) ring = read("village_ring",stage)
        val inside = next !in listOf("page","village","street")
        if (inside) {
            // Persist the shell while exchanging the interactive objects on the desk.
            for (layer in interiors) {
                if (layer !in cabin) cabin[layer] = read(layer,if (layer=="mirror") wardrobe else stage)
            }
        }
        val model = cabin[next] ?: read(next,focus)
        val objects = nodes(model,"WS_")
        layout.optJSONObject(next)?.keys()?.forEach { check(it in objects) { "Missing $next/$it" } }
        ready = false
        scene?.let { if (it !in cabin.values) it.destroy() }
        scene = model
        origins.clear()
        shown = next
        parts = objects
        for ((name,layer) in cabin) {
            layer.enabled = inside && (name != "mirror" || next != "star")
            // The rear mail, locomotive, track and skylight remain in the
            // room. Only the loose tools on the table are exchanged.
            if (inside && (name=="desk" || name=="sky")) {
                val pieces = if (name == next) objects else nodes(layer,"WS_")
                pieces.getValue("tools").enabled = name == next
                if (name == next) pieces.getValue("tools").transform.position = Vector3.ZERO
                if (name=="desk" && next=="desk") {
                    for (id in listOf("wish","clip","train")) at(id)
                    rotate("wish")
                }
            }
            if (name=="mirror" && next=="desk") {
                layer.transform.position = Vector3.ZERO
                for ((id,obj) in nodes(layer,"WS_")) {
                    obj.enabled = !id.startsWith("wear_")
                    if (id.startsWith("rack_")) obj.scale(1f)
                }
            }
        }
        if (inside) cabin["mirror"]?.applyOutfit(s.outfit)
        if (next=="star") model.applyOutfit(s.outfit)
        sky?.enabled = true
        ring?.apply {
            enabled = true
            scale(if (inside) 1.88f else 1f)
            transform.position = if (inside) Vector3(0f,-.36f,0f) else Vector3.ZERO
        }
        face(0f)
        if (next == "page" || next == "street") {
            model.transform.setPosition(Vector3(0f,-.15f,-1.22f))
                .setEulerAngles(EulerAngles(24f,0f,0f))
            model.scale(1.77f)
        }
        val outside = next == "village" || next == "page" || next == "street"
        key.components[DirectionalLightComponent::class.java]?.apply {
            intensity = if (next=="village") 1040f else if (outside) 1280f else 1340f
            color = if (outside) Color4(.6f,.72f,1f,1f) else Color4(1f,.71f,.5f,1f)
        }
        warm.transform.position = if (next=="village") Vector3(1.17f,-.165f,-3.02f)
            else if (next in listOf("desk","mix","sky")) Vector3(-.615f,.315f,-1.76f)
            else Vector3(-.37f,.50f,-.54f)
        rim.transform.position = if (next=="village") Vector3(-1.26f,.22f,-2.3f) else Vector3(.68f,.57f,-1.12f)
        leaving = false
        orientation = 0f
        model.enabled = true
        apply(s)
        ready = true
        Log.i(TAG, "Stage $next, ${objects.size} groups")
    }

    private fun show(name: String, p: Vector3, scale: Float = 1f, spin: Float = 0f, pitch: Float = 0f) {
        fx.getValue(name).apply {
            enabled = true
            transform.setPosition(p).setEulerAngles(EulerAngles(pitch,0f,spin))
            scale(scale.coerceAtLeast(.001f))
        }
    }
    private fun at(name: String, dx: Float = 0f, dy: Float = 0f, dz: Float = 0f) {
        parts.getValue(name).transform.position = position(name) + Vector3(dx,dy,dz)
    }
    private fun rotate(name: String, x: Float = 0f, y: Float = 0f, z: Float = 0f) {
        parts.getValue(name).transform.setEulerAngles(EulerAngles(x,y,z))
    }

    fun apply(s: WorkshopState) {
        stage.enabled = s.beat != Beat.LETTER
        hits.values.forEach { it.enabled = false }
        fx.values.forEach { it.enabled = false }
        when (s.beat) {
            Beat.PAGE -> target("go",Vector3(0f,-.06f,-1.06f))
            Beat.VILLAGE -> target("lodge",position("lodge"))
            Beat.MAIL -> {
                target("wish",position("wish"))
                for (k in WorkshopState.stacks) {
                    target(k,position(k) + Vector3(0f,if (k=="stack0") .10f else .018f,.035f),
                        if (k in s.tried) "下层白信" else "未抽取")
                }
            }
            Beat.LETTER -> target("clip",Vector3(.01f,-.07f,-.91f))
            Beat.RECIPE, Beat.CRYSTAL -> {
                for (k in ingredients.keys) {
                    val slot = s.bowl.indexOf(k)
                    val obj = parts.getValue(k)
                    obj.scale(if (slot == -1) 1f else .54f)
                    val p = if (slot < 0) position(k) else position("plate$slot") +
                        Vector3(0f,.011f + .27f*layout.getJSONObject(shown).getJSONArray(k).getDouble(4).toFloat(),0f)
                    obj.transform.position = p
                    if (s.beat == Beat.RECIPE) target(k,p,if (slot == -1) "待加入" else "已放入，可取回")
                }
                for (i in 0..2) parts.getValue("ice$i").enabled = s.outcome == "ice"
                parts.getValue("drops").enabled = false
                if (s.beat == Beat.CRYSTAL) {
                    target("fold",Vector3(0f,-.023f,-.96f))
                    show("sample", Vector3(0f,-.023f,-.97f),.94f)
                }
            }
            Beat.TEAR, Beat.OPEN, Beat.SNOW -> {
                val opened = s.beat == Beat.SNOW
                for (k in listOf("pine","cast")) parts.getValue(k).enabled = opened && s.pattern=="pine"
                if (!opened) {
                    target(if (s.beat == Beat.OPEN) "open" else "tear",Vector3(0f,.013f,-.88f))
                    show("triangle",Vector3(0f,.013f,-.91f),.967f)
                    if (s.pattern.isNotEmpty()) show(s.pattern,Vector3(0f,-.007f,-.90f),.32f)
                } else {
                    target("mirror",Vector3(.68f,-.09f,-1.41f))
                    if (s.pattern != "pine") {
                        show(s.pattern+"Cast",Vector3(0f,1.102f,-3.014f),1.78f, pitch=-27f)
                    }
                }
            }
            Beat.DRESS -> {
                scene?.applyOutfit(s.outfit)
                for (k in clothes.keys) {
                    val on = k in s.worn
                    parts.getValue("wear_$k").enabled = on
                    parts["base_$k"]?.enabled = !on
                    val rack = parts.getValue("rack_$k")
                    rack.scale(if (on) .48f else 1f)
                    target(k,position("rack_$k")+Vector3(0f,0f,.106f),if (on) "已穿上，可放回" else "尚未穿戴")
                }
                if (s.worn.size == 8) target("raise",Vector3(0f,0f,-1.72f))
            }
            Beat.HAND -> target("turn",position("mitten")+Vector3(0f,.066f,0f))
            Beat.STREET -> {
                show("letter",Vector3(-.284f,-.109f,-.89f),.62f,10f)
                show(s.pattern,Vector3(-.217f,-.144f,-.86f),.33f)
            }
        }
    }

    suspend fun turn(flipped: Boolean) {
        val begin = orientation
        animateFor(790) {
            orientation = begin + ((if (flipped) 156f else 0f) - begin) * smooth(it)
            rotate("mitten", y = orientation)
            rotate("reflection", y = -orientation)
        }
    }

    suspend fun exit(id: String) {
        leaving = true
        animateFor(when (id) { "go" -> 920L; "lodge","leave" -> 690L; else -> 360L }) { t ->
            val a = smooth(t)
            when (id) {
                "go" -> {
                    for (i in 0..1) {
                        val sign=if (i==0) -1f else 1f
                        show("rail$i",Vector3(sign*.17f,-.31f-a*.39f,-.82f+a*.44f),1f,sign*17f,-48f)
                        show("cloud$i",Vector3(sign*(.19f+a*.65f),-.02f-a*.3f,-.86f+a*.58f),.86f)
                    }
                    scene?.scale(1.77f*(1-a*.99f))
                }
                "lodge" -> {
                    rotate("door",y = -66f*a)
                    show("lamp",Vector3(1.33f,-.38f,-3.18f),1+52*a*a)
                }
                "clip", "mirror" -> parts.getValue("tools").transform.position = Vector3(0f,-.28f*a,0f)
                "leave" -> scene?.scale(1f-.97f*a)
                else -> scene?.transform?.position = Vector3(0f,-.035f*a,-.18f*a)
            }
        }
    }

    fun tick(s: WorkshopState, t: Float) {
        if (!ready || s.beat.set != shown || leaving) return
        val a = smooth(t*1.43f)
        when (s.beat) {
            Beat.PAGE -> Unit
            Beat.VILLAGE -> {
                // Move only the far-off ribbons. Stars and the horizon stay fixed.
                veils["Jade"]?.transform?.setEulerAngles(EulerAngles(0f,6.4f*sin(.22f*t),0f))
                veils["Violet"]?.transform?.setEulerAngles(EulerAngles(0f,-4.5f*sin(.17f*t),0f))
                rotate("bell",z=10f*sin(3*t))
                rotate("deer",x=7f*sin(4*t),z=3f*sin(2*t))
                val scrape = (t % 7f)
                rotate("paw",x=if (scrape<1.4f) 22f*abs(sin(scrape*4.49f)) else 0f)
                at("sleigh",dx=1.1f*sin(t*.29f),dy=.095f*sin(t))
                show("lamp",Vector3(1.21f,-.55f,-3.34f),2.6f+.73f*sin(t*3))
                if (a < 1) scene?.transform?.position = Vector3(0f,0f,-.52f*(1-a))
                else scene?.transform?.position = Vector3.ZERO
            }
            Beat.MAIL, Beat.LETTER -> {
                val travel = .05f+.148f*sin(t*.81f)
                at("train",dx=travel,dz=.081f*travel)
                if (s.branch.isNotEmpty()) show(s.branch,Vector3(-.035f,-.03f,-.89f),.76f+.29f*a,3*sin(t*3))
                if (s.beat == Beat.LETTER) {
                    at("wish",.118f*a,.226f*a,.184f*a)
                    rotate("wish",x=62f*a,y=-6f*a)
                    val clamp = smooth((t-3.64f)*5f)
                    at("clip",-.081f*clamp,.405f*clamp,.37f*clamp)
                }
            }
            Beat.RECIPE, Beat.CRYSTAL -> {
                if (s.outcome == "rain" || s.outcome == "warm") {
                    val plate = position("plate"+s.bowl.indexOf("cloud"))
                    show("rain",plate+Vector3(0f,.26f-(t% .43f)*.16f,.05f),1.07f)
                }
                if (s.outcome in listOf("boat","bird")) show(s.outcome,Vector3(0f,.07f+.035f*sin(6*t),-1.08f),
                    .94f,if (s.outcome=="bird") 12f*sin(8*t) else 5f*sin(2*t))
                if (s.outcome == "ice") for (i in 0..2) at("ice$i",-.066f,.19f*(1-smooth((t-.12f*i)*3)),.07f)
                if (s.beat == Beat.CRYSTAL) {
                    show("crystal",Vector3(0f,-.023f,-.95f),a)
                    show("crease",Vector3(0f,-.023f,-.946f),smooth(t*2f-.8f))
                }
            }
            Beat.TEAR, Beat.OPEN, Beat.SNOW -> {
                val spread = if (s.beat == Beat.SNOW) a else 0f
                for (i in 0..5) {
                    val p = position("roof$i")
                    at("roof$i", dx=(spread-1)*p.x*.33f,dy=(spread-1)*(p.y-1.104f)*.33f,
                        dz=(spread-1)*(p.z+3.04f)*.33f)
                    if (spread < 1) show("cover$i",Vector3(0f,1.104f,-3.014f),1.79f*(1-spread),i*60f+spread*14f,-26f)
                    else fx.getValue("cover$i").enabled=false
                }
                at("hand0",dx=.053f*(1-spread),dy=.008f*sin(2*t))
                at("hand1",dx=-.053f*(1-spread),dy=.008f*sin(2*t+.35f))
                if (s.beat == Beat.SNOW) {
                    parts.getValue("pine").scale(.98f)
                    val fall = 1-smooth((t-.16f)*1.14f)
                    if (s.pattern != "pine") {
                        show(s.pattern,Vector3(0f,.026f+.32f*fall,-.929f),.77f,18f*fall)
                        show("pine1",Vector3(.18f,-.034f+.38f*(1-smooth((t-.52f)*1.48f)),-.873f),.36f)
                    } else at("pine",dy=.32f*fall-.006f)
                    show(s.pattern+"Shadow",Vector3(0f,-.252f,-1.32f),.65f,pitch=-90f)
                    for (i in 0..3) show("lamp$i",Vector3(.58f+i*.045f,-.111f+.02f*i,-1.44f),smooth((t-.26f*i)*3))
                }
            }
            Beat.DRESS -> clothes.keys.forEachIndexed { i,k ->
                if (k !in s.worn) show("lamp$i",position("rack_$k")+Vector3(if(i<4) -.12f else .12f,.015f,.18f),
                    1.26f)
            }
            Beat.HAND -> {
                at("mitten",dy=.011f*sin(2*t))
                at("reflection",dy=.011f*sin(2*t))
            }
            Beat.STREET -> scene?.scale(.22f+1.55f*a)
        }
    }
}
