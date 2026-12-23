package com.rujuan.reader.content

import com.rujuan.reader.content.WaitFor.*

internal enum class WaitFor(val at: Int, val text: String) {
    CAT(12700, "摸摸橘猫"), ERASE(9000, "擦掉这一行"), SOCK(19950, "把信放进红袜"),
    RECEIVE(22000, "接住雪花"), MAIL(40900, "把卡投进邮筒"),
    LETTER(8920, "捡起厚信封"), SEAL(48500, "按下红印 · 确认"),
    VILLAGE(7650, "走进云上工坊"), KNOCK(13200, "敲窗"),
    MOVE(16800, "让到窗边"), WEDGE(31920, "转动半块橡皮"),
    REPLY(52200, "回应孩子"), SLOW(67800, "托住雪花"), PICK(71800, "挑一片雪"), GIVE(72200, "递给小手"),
    TURN(3960, "翻开贺卡"), WORD(27400, "最喜欢的东西"), TREE(1000, "拉出树枝"),
    ROCK(6370, "按一下树干"), AGAIN(7390, "再按一下"), FIT(8410, "垫上小楔子"), LIGHT(9360, "按稳，点亮星星")
}

internal class SnowTimeline(val id: String, val duration: Int) {
    private val stops = run {
        when (id) {
            "roof" -> listOf(CAT)
            "sock" -> listOf(ERASE, SOCK)
            "post" -> listOf(RECEIVE, MAIL)
            "seal" -> listOf(LETTER, SEAL)
            "cloud" -> listOf(VILLAGE)
            "window" -> listOf(KNOCK, MOVE, WEDGE, REPLY, SLOW, PICK, GIVE)
            "reply" -> listOf(TURN, WORD)
            "tree-extra" -> listOf(TREE, ROCK, AGAIN, FIT, LIGHT)
            else -> error("Unknown spread $id")
        }
    }
    var ms = 0
        private set
    private var index = 0
    val waiting get() = stops.getOrNull(index)?.takeIf { it.at == ms }
    val complete get() = ms == duration
    var held = 0
        private set
    val taps = mutableListOf<Int>()
    var answer = ""
        private set
    var choice = ""
        private set
    var snowing = false
        private set

    fun advance(delta: Int) {
        require(delta >= 0)
        val wait = waiting
        if (wait != null) {
            held += delta
            if ((wait == WaitFor.CAT && held >= 1750) || (wait == WaitFor.REPLY && held >= 5000)) accept(wait)
        } else ms = (ms + delta).coerceAtMost(stops.getOrNull(index)?.at ?: duration)
    }

    fun accept(expected: WaitFor, value: String = ""): Boolean {
        if (expected != waiting) return false
        when (expected) {
            WaitFor.KNOCK -> {
                if (taps.isNotEmpty() && held - taps.last() < 140) return false
                taps.add(held)
                if (taps.size < 3) return true
                ms = 14400
            }
            WaitFor.REPLY -> {
                if (value !in listOf("nod", "shake", "touch", "")) return false
                answer = value
            }
            WaitFor.PICK -> {
                if (value !in cuts && value !in WorkshopState.freeCuts) return false
                choice = value
            }
            WaitFor.WORD -> snowing = true
            else -> Unit
        }
        held = 0
        index++
        return true
    }

    // The last blue line is longer than the camera shot. Keep the letter face up
    // and the room dry until the reader deliberately touches the words.
    val poseMs: Int get() = when {
        id == "reply" && ms > 24400 && !snowing -> 24400
        id == "reply" && snowing -> minOf(ms, 24400 + (ms - WaitFor.WORD.at)*3)
        waiting == WaitFor.KNOCK && taps.isNotEmpty() && held-taps.last() < 240 ->
            (if (taps.size == 1) 13390 else 13660) + held-taps.last()
        else -> ms
    }
}
