package com.rujuan.reader.content

import com.rujuan.reader.content.WaitFor.*
import kotlin.math.roundToInt

// Keep the three silhouettes in the dark gap above the child's hand.
internal object SnowRow {
    const val y = .079f
    private const val center = -.028f
    private const val step = .032f
    fun x(index: Int) = center + (index - 1) * step
    fun index(x: Float) = ((x-center)/step + 1).roundToInt().coerceIn(0,2)
}

internal enum class WaitFor(val at: Int, val text: String) {
    CAT(12700, "摸摸橘猫"), ERASE(9000, "擦掉这一行"), SOCK(19950, "把信放进红袜"),
    RECEIVE(22000, "接住雪花"),
    LETTER(8920, "捡起厚信封"), SEAL(48500, "按下红印 · 确认"),
    VILLAGE(7650, "走进极地工坊"), KNOCK(13200, "敲窗"),
    MOVE(16800, "让到窗边"),
    REPLY(52200, "回应孩子"), SLOW(67800, "托住雪花"), PICK(71800, "挑一片雪"), GIVE(72200, "递给小手"),
    TURN(3960, "翻开贺卡"), WORD(27400, "最喜欢的东西"), TREE(1000, "拉出树枝"),
    ROCK(6370, "按一下树干"), AGAIN(7390, "再按一下"), FIT(8410, "垫上小楔子"), LIGHT(9360, "按稳，点亮星星")
}

// The clock keeps the source spread's time base for poses, props and WAV IDs.
// Only gates in this half-open interval can block the reader on this page.
internal class SnowTimeline(
    val id: String, endMs: Int, startMs: Int = 0, lastShot: Boolean = true,
    private val speechEndMs: Int = 0, val singlePick: Boolean = false
) {
    private val finishMs = maxOf(endMs, speechEndMs)
    // The old continuous clip folds the set flat over its last 410 ms.
    // Hold the last open frame while the reader decides when to turn.
    private val lastPose = if (lastShot) endMs else maxOf(startMs, endMs - 500)
    private val stops = run {
        when (id) {
            "roof" -> listOf(CAT)
            "sock" -> listOf(ERASE, SOCK)
            "post" -> listOf(RECEIVE)
            "seal" -> listOf(LETTER, SEAL)
            "cloud" -> listOf(VILLAGE)
            "window" -> listOf(KNOCK, MOVE, REPLY, SLOW, PICK, GIVE)
            "reply" -> listOf(TURN, WORD)
            "tree-extra" -> listOf(TREE, ROCK, AGAIN, FIT, LIGHT)
            else -> error("Unknown spread $id")
        }
    }.filter { it.at in startMs until endMs && !(singlePick && (it == SLOW || it == GIVE)) }
    // Gate ownership follows the original cut, even when the new reading runs longer.
    private fun stopAt(gate: WaitFor) = when {
        stops.size == 1 && (gate == LETTER || gate == VILLAGE || gate == TURN) -> maxOf(gate.at, speechEndMs)
        else -> gate.at
    }
    var ms = startMs
        private set
    private var index = 0
    val waiting get() = stops.getOrNull(index)?.takeIf { stopAt(it) == ms }
    val complete get() = ms == finishMs && waiting == null
    val reading get() = ms < speechEndMs
    // An early tap is an intention to turn, never a cue to seek past speech.
    fun turnPostcard(): Boolean {
        if (id != "reply" || reading) return false
        if (ms < TURN.at) advance(TURN.at - ms)
        return accept(TURN)
    }
    var held = 0
        private set
    val taps = mutableListOf<Int>()
    var answer = ""
        private set
    var choice = ""
        private set
    var snowing = false
        private set

    // When clicking a printed word takes us to the next shot, use that
    // click exactly once. Opening the shot by a page turn waits at the word.
    fun openLetter(pending: WaitFor?): Boolean {
        require(id == "reply" || id == "seal")
        advance(finishMs - ms)
        return (pending == WaitFor.SEAL || pending == WaitFor.WORD) && accept(checkNotNull(pending))
    }

    fun advance(delta: Int) {
        require(delta >= 0)
        val wait = waiting
        if (wait != null) {
            held += delta
            if ((wait == WaitFor.CAT && held >= 1750) || (wait == WaitFor.REPLY && held >= 5000)) accept(wait)
        } else ms = (ms + delta).coerceAtMost(stops.getOrNull(index)?.let(::stopAt) ?: finishMs)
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

    // Select by cue ID so editing a subtitle cannot disconnect a response.
    fun branchFor(stem: String): String = when (stem) {
        "window-52300" -> answer
        "window-72260" -> when (choice) {
            "pine", "" -> ""
            "moon", "six" -> choice
            else -> "own"
        }
        else -> ""
    }

    val poseMs: Int get() = when {
        waiting == WaitFor.KNOCK && taps.isNotEmpty() && held-taps.last() < 240 ->
            (if (taps.size == 1) 13390 else 13660) + held-taps.last()
        else -> minOf(ms,lastPose)
    }
}

/** The room keeps its own clock so the last voice line and snow continue during the pull. */
internal fun pulledTree(pullMs: Int) = SnowTimeline("tree-extra",12000).also {
    it.advance(WaitFor.TREE.at)
    it.accept(WaitFor.TREE)
    it.advance(pullMs)
}
