package com.rujuan.reader.content

internal val clothes = linkedMapOf(
    "hat" to "帽子", "glasses" to "圆眼镜", "beard" to "白胡子", "gloves" to "红手套",
    "wig" to "白假发", "coat" to "外套", "pants" to "红裤", "boots" to "靴子"
)
internal val finishes = linkedMapOf(
    "hat" to listOf("绯红", "松绿", "宝蓝"),
    "glasses" to listOf("黄铜", "墨黑", "莓红"),
    "coat" to listOf("绯红", "松绿", "宝蓝")
)

internal data class Outfit(val colors: Map<String,Int> = emptyMap()) {
    fun selection(part: String) = colors[part] ?: 0
    fun next(part: String): Outfit {
        val options = finishes[part] ?: return this
        return Outfit(colors + (part to (selection(part)+1)%options.size))
    }
}

internal val ingredients = linkedMapOf("cloud" to "云", "paper" to "白纸", "wind" to "冷风", "fire" to "火")
internal val cuts = linkedMapOf("moon" to "月牙", "pine" to "六支松针", "six" to "六角星")
internal val lines = listOf("原来，极地的夜晚这么亮。", "难怪要招人。", "亲爱的圣诞老人，我想看一次真的雪。",
    "一场雪，得放哪三样？", "这一步，我好像会。", "妈，你撕的那种……也能下。")

internal enum class Beat(val set: String) {
    PAGE("page"), VILLAGE("village"), MAIL("desk"), LETTER("desk"), RECIPE("mix"),
    CRYSTAL("mix"), TEAR("sky"), OPEN("sky"), SNOW("sky"), DRESS("mirror"), HAND("star"), STREET("street")
}

internal data class WorkshopState(
    val beat: Beat = Beat.PAGE,
    val branch: String = "",
    val tried: Set<String> = emptySet(),
    val bowl: List<String> = emptyList(),
    val pattern: String = "",
    val worn: Set<String> = emptySet(),
    val outfit: Outfit = Outfit(),
    val flipped: Boolean = false,
    val seenStar: Boolean = false
) {
    val outcome get() = when {
        "fire" in bowl && "paper" in bowl -> if ("wind" in bowl) "bird" else "boat"
        "fire" in bowl && "cloud" in bowl -> "warm"
        "wind" in bowl && "cloud" in bowl -> "ice"
        "cloud" in bowl -> "rain"
        else -> ""
    }
    val hint get() = when (beat) {
        Beat.PAGE -> "第 12–17 页　·　极地工坊"
        Beat.VILLAGE -> "右边有间小屋，门缝里透着光。"
        Beat.MAIL -> when (branch) {
            "dog" -> "黄信封里，钻出一只伸懒腰的纸狗。"
            "fish" -> "方格纸上有一碗鱼，已经热了两次。"
            else -> if (tried.isEmpty()) "抽一封信吧。桌边那张白纸卷起来了。" else "再往下翻一封，也许就找到了。"
        }
        Beat.LETTER -> "下沿还折着。先把这封信夹好。"
        Beat.RECIPE -> when (outcome) {
            "warm" -> "只有一场温雨……把火取出来试试。"
            "boat" -> "折出一只纸船。点火罩把火取回。"
            "bird" -> "纸鸟拍了拍翅膀。换掉火试试？"
            "ice" -> "三颗冰粒落进铜盘。还差一张白纸。"
            "rain" -> "云下起了雨。怎样才能把水冻住？"
            else -> "点材料放进浅窝，再点一次取回。　${bowl.size} / 3"
        }
        Beat.CRYSTAL -> "六道冰纹，和妈妈的纸样一模一样。"
        Beat.TEAR -> "沿纸边划一下，或选一种花纹。"
        Beat.OPEN -> "点纸心，也可以用两手拉开。"
        Beat.SNOW -> "天窗开了。带上纸样，去右边的镜子前吧。"
        Beat.DRESS -> if (worn.size == clothes.size) "穿齐了！举起手看看。" else {
            val missing = clothes.keys.first { it !in worn }
            "${worn.size} / 8　是不是还差${clothes[missing]}？点衣物或下方按钮，再点放回。"
        }
        Beat.HAND -> if (seenStar) "那颗少了一个角的星……该出发了。" else "看看手背的星。点一下手套，翻过手掌。"
        Beat.STREET -> "带着${cuts[pattern] ?: "自己的花纹"}和那封信，来到入夜的街口。"
    }

    // A late pointer release from a previous scene is always a no-op.
    fun act(key: String): WorkshopState = when (beat) {
        Beat.PAGE -> if (key == "go") copy(beat = Beat.VILLAGE) else this
        Beat.VILLAGE -> if (key == "lodge") copy(beat = Beat.MAIL) else this
        Beat.MAIL -> when {
            key == "putBack" -> copy(branch = "")
            key == "wish" || key in tried -> copy(beat = Beat.LETTER, branch = "")
            key in stacks -> copy(branch = if (stacks.indexOf(key) % 2 == 0) "dog" else "fish", tried = tried + key)
            else -> this
        }
        Beat.LETTER -> if (key == "clip") copy(beat = Beat.RECIPE) else this
        Beat.RECIPE -> {
            val mix = when {
                key !in ingredients -> bowl
                key in bowl -> bowl - key
                bowl.size < 3 -> bowl + key
                else -> bowl
            }
            copy(bowl = mix, beat = if (mix.size == 3 && "fire" !in mix) Beat.CRYSTAL else Beat.RECIPE)
        }
        Beat.CRYSTAL -> if (key == "fold") copy(beat = Beat.TEAR) else this
        Beat.TEAR -> if (key in cuts || key in freeCuts) copy(beat = Beat.OPEN, pattern = key) else this
        Beat.OPEN -> if (key == "open") copy(beat = Beat.SNOW) else this
        Beat.SNOW -> when (key) {
            "again" -> copy(beat = Beat.TEAR, pattern = "")
            "mirror" -> copy(beat = Beat.DRESS)
            else -> this
        }
        Beat.DRESS -> when {
            key.startsWith("style:") && key.substringAfter(':') in finishes -> {
                val part = key.substringAfter(':')
                copy(worn = worn + part, outfit = outfit.next(part))
            }
            key == "dressAll" -> copy(worn = clothes.keys.toSet())
            key in clothes -> copy(worn = if (key in worn) worn - key else worn + key)
            key == "raise" && worn.size == clothes.size -> copy(beat = Beat.HAND)
            else -> this
        }
        Beat.HAND -> when (key) {
            "turn" -> copy(flipped = !flipped, seenStar = true)
            "leave" -> if (seenStar) copy(beat = Beat.STREET) else this
            else -> this
        }
        Beat.STREET -> if (key == "replay") WorkshopState() else this
    }
    companion object {
        val stacks = List(5) { "stack$it" }
        val freeCuts = List(24) { "cut$it" }
    }
}
