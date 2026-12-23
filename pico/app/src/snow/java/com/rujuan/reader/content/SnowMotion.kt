package com.rujuan.reader.content

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import java.io.DataInputStream
import kotlin.math.*

private class Track(val owner: Entity, val kind: Int, val name: String, val keys: FloatArray) {
    private val width = if (kind == 1) 5 else 4
    private var j = 0
    private var last = -1f
    fun apply(seconds: Float) {
        val t = seconds.coerceIn(keys[0], keys[keys.size - width])
        if (last == t) return
        last = t
        if (keys[j] > t) j = 0
        while (j+width < keys.size && keys[j+width] <= t) j += width
        val k = minOf(keys.size-width, j+width)
        val f = if (j==k) 0f else (t-keys[j])/(keys[k]-keys[j])
        fun v(d:Int) = keys[j+d]*(1-f) + keys[k+d]*f
        val pose = owner.transform
        when (kind) {
            0 -> pose.position = Vector3(v(1), v(2), v(3))
            1 -> {
                fun q(a: Int) = Quat(keys[a+1], keys[a+2], keys[a+3], keys[a+4])
                pose.setQuaternion(if (f==0f) q(j) else Quat.slerp(q(j),q(k),f))
            }
            2 -> {
                val visible = maxOf(v(1),v(2),v(3)) > .0001f
                owner.enabled = visible
                if (visible) pose.scaleVector = Vector3(v(1), v(2), v(3))
            }
        }
    }
}

internal const val PREFIX = "books/window-snow/"

internal class SnowMotion(assets: AssetManager, id: String, root: Entity) {
    val parts = mutableMapOf<String,Entity>()
    private val tracks: List<Track>
    private var frame = -1
    init {
        val nodes = mutableMapOf<String,Entity>()
        fun visit(entity: Entity) {
            val key = entity.getName().orEmpty()
            if (key.startsWith("RJ_")) nodes[key] = entity
            entity.getChildren().forEach(::visit)
        }
        visit(root)
        tracks = DataInputStream(assets.open("$PREFIX$id.motion").buffered()).use { stream ->
            check(stream.readInt() == 12)
            List(stream.readInt()) {
                val key = "RJ_" + stream.readInt()
                val kind = stream.readInt()
                val name = stream.readUTF()
                val entity = checkNotNull(nodes[key]) { "Missing $key / $name on $id, got ${nodes.size}" }
                parts[name] = entity
                Track(entity,kind,name,FloatArray(stream.readInt()*(if (kind==1) 5 else 4)) { stream.readFloat() })
            }
        }
        Log.i(TAG,"Motion $id tracks=${tracks.size} joints=${parts.size}")
        draw(0)
    }
    fun draw(ms: Int) {
        val tick = (ms * 12 + 500) / 1000
        if (tick == frame) return
        frame = tick
        val t = tick / 12f
        for (track in tracks) track.apply(t)
    }
}
