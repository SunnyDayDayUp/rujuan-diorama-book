package com.rujuan.reader.content

import kotlin.math.abs

internal data class Edition(val id: String, val title: String, val locked: Boolean = false) {
    val accessibleLabel get() = if (locked) "$title，已锁定" else title
}

// A mixed shelf waits for a reader's choice. Never skip over a visible lock.
internal fun List<Edition>.autoOpen(featured: String?) =
    singleOrNull()?.takeIf { !it.locked && it.id == featured }
internal fun Edition.asset(name: String) = "books/$id/$name"
internal fun shelfX(index: Int, count: Int): Float =
    (index - (count - 1) * .5f) * minOf(.098f, .60f / maxOf(1, count - 1))

internal object BookSize {
    const val MIN = .75f
    const val MAX = 1.35f
    const val BASE = 1.32f

    fun clamp(current: Float, requested: Float): Float =
        if (requested.isFinite() && requested > 0) requested.coerceIn(MIN, MAX) else current
}

internal fun smooth(t: Float): Float = t.coerceIn(0f, 1f).let { it * it * (3 - 2 * it) }

// Captured drags also work with a controller or without hand tracking permission.
// The cover only accepts taps. No motion of the pointer can change the pose.
internal class BookStroke(
    val id: Long, private val startMs: Long, private val open: Boolean,
    private val onTitle: Boolean, private val x0: Float, private val y0: Float
) {
    enum class Action { NONE, OPEN, NEXT, PREVIOUS }
    private var dx = 0f
    private var extent = 0f
    private var maxVertical = 0f

    fun move(x: Float, y: Float) {
        dx = x - x0
        extent = maxOf(extent, abs(dx))
        maxVertical = maxOf(maxVertical, abs(y - y0))
    }

    fun isTap(timeMs: Long) = open && maxOf(extent, maxVertical) <= .02f && timeMs - startMs < 650
    fun release(timeMs: Long): Action {
        if (!open && onTitle && maxOf(extent, maxVertical) <= .016f && timeMs - startMs < 550)
            return Action.OPEN
        if (open && abs(dx) >= .061f && abs(dx) > 1.45f * maxVertical &&
            abs(dx) >= extent * .65f) {
            return if (dx < 0f) Action.NEXT else Action.PREVIOUS
        }
        return Action.NONE
    }

}

// Palm samples in metres about the line between the viewer and the book.
// A rolling window allows the hand to rest before the beginning of a sweep.
internal class PalmSweep {
    private data class Sample(val x: Float, val y: Float, val depth: Float, val ms: Long)
    private val history = ArrayDeque<Sample>()

    fun reset() = history.clear()

    fun sample(x: Float, y: Float, depth: Float, ms: Long): BookStroke.Action {
        if (depth !in .16f..1.05f || x !in -0.47f..0.47f || y !in -0.34f..0.24f) {
            reset()
            return BookStroke.Action.NONE
        }
        val previous = history.lastOrNull()
        if (previous != null && (ms - previous.ms !in 0..130 ||
                abs(previous.x - x) > .105f || abs(previous.depth - depth) > .105f)) reset()
        while (history.isNotEmpty() && ms - history.first().ms > 720) history.removeFirst()
        history.addLast(Sample(x, y, depth, ms))
        if (history.size < 4) return BookStroke.Action.NONE
        val start = history.first()
        val dx = x - start.x
        // Avoid turning when reaching forward for a control or lifting a hand.
        if (abs(y - start.y) > .10f || abs(depth - start.depth) > .11f) {
            reset()
            return BookStroke.Action.NONE
        }
        if (ms - start.ms < 85 || abs(dx) < .14f || abs(dx) < abs(y - start.y) * 1.85f ||
            minOf(start.x, x) > .065f || maxOf(start.x, x) < -.065f)
            return BookStroke.Action.NONE
        reset()
        return if (dx < 0) BookStroke.Action.NEXT else BookStroke.Action.PREVIOUS
    }
}

// Limit the effect of particles and scenery outside the physical spread.
internal data class SpreadBounds(
    val halfWidth: Float = .25f,
    val halfDepth: Float = .16f,
    val below: Float = .038f,
    val above: Float = .145f
) {
    fun bounded() = SpreadBounds(
        halfWidth.coerceIn(.25f, .31f), halfDepth.coerceIn(.16f, .275f),
        below.coerceIn(.038f, .064f), above.coerceIn(.145f, .24f)
    )
}

// Distance from the centre of the volume to the bottom of the rotated book.
// yX/yY/yZ are the vertical components of the three rotated local axes.
internal fun toolbarY(open: Boolean, zoom: Float, yX: Float, yY: Float, yZ: Float,
                     gapCm: Int, adjusting: Boolean, bounds: SpreadBounds = SpreadBounds()): Float {
    val scale = zoom * BookSize.BASE
    val bottom = if (open) {
        .010f + scale * (bounds.halfWidth * abs(yX) + bounds.halfDepth * abs(yZ) +
            if (yY >= 0) bounds.below * yY else -bounds.above * yY)
    } else {
        -.044f + scale * (.125f * abs(yX) + .16f * abs(yY) + .029f * abs(yZ))
    }
    val halfHeight = if (adjusting) .085f else if (open) .062f else .049f
    val gap = gapCm.coerceIn(1, 20) / 100f
    return -(bottom + gap + halfHeight).coerceIn(.105f, .58f - halfHeight)
}

// Metres in the reading volume. The tree grows to the right, so keep the
// caption on the left. Reserve space for the panel even at maximum zoom.
internal fun snowCaptionX(zoom: Float, width: Float): Float =
    -(width * 1.77f * zoom + .155f).coerceAtMost(.84f)

// Move the whole reading group towards the system move/close bar. Preserve
// the user-selected book-to-toolbar gap and leave the bottom controls unclipped.
internal fun snowOriginY(toolbar: Float): Float = (-.51f - toolbar).coerceIn(-.16f, 0f)

internal data class Cue(
    val speaker: String, val text: String, val start: Int, val end: Int,
    val extraId: String? = null,
    val sourceStart: Int = start,
    val branchOnly: Boolean = false
)

// The first column appears at the right, and each is read top to bottom.
// Avoid breaking a Chinese phrase immediately before its punctuation.
internal fun verticalColumns(text: String): List<String> {
    val columns = mutableListOf<String>()
    var offset = 0
    while (offset < text.length) {
        var end = minOf(offset + 6, text.length)
        while (end < text.length && end > offset + 1 && text[end] in "。、，！？…”—") end--
        columns.add(text.substring(offset, end))
        offset = end
    }
    return columns.asReversed()
}

// The emulator can emit the open-hand pose as a final scale sample immediately
// before onScaleEnd. Confirm each delta with the next live sample, dropping the
// unconfirmed release frame. A new gesture always starts at the current size.
internal class PinchScale {
    private var pending = 1f

    fun reset() { pending = 1f }

    fun advance(delta: Float): Float {
        val confirmed = pending
        pending = if (delta in .65f..1.5f) delta else 1f
        return confirmed
    }
}
