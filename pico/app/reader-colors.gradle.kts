import groovy.json.JsonOutput
import groovy.json.JsonSlurper
import java.nio.ByteBuffer
import java.nio.ByteOrder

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
