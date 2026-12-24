package com.rujuan.reader.content

import org.junit.Assert.*
import org.junit.Test

class InteractionTest {
    @Test fun mixedShelvesWaitAndLockedShellsNeverAutoOpen() {
        val featured = Edition("snow", "雪")
        val shell = Edition("sample", "样书", locked = true)
        assertEquals(featured, listOf(featured).autoOpen("snow"))
        assertNull(listOf(featured, shell).autoOpen("snow"))
        assertNull(listOf(shell).autoOpen("sample"))
        assertNull(listOf(featured).autoOpen("sample"))
        assertEquals("样书，已锁定", shell.accessibleLabel)
        assertEquals("雪", featured.accessibleLabel)
    }

    @Test fun samePageNamesAreIsolatedByEdition() {
        val first = Edition("a", "甲")
        val second = Edition("b", "乙")
        for (file in listOf("book.json", "spine.glb", "cover.glb", "narration/opening.m4a")) {
            assertEquals("books/a/$file", first.asset(file))
            assertNotEquals(first.asset(file), second.asset(file))
        }
    }

    @Test fun bookSpinesAndGrabTargetsAreCentredAndSeparated() {
        for (size in 1..5) {
            val positions = (0 until size).map { shelfX(it, size) }
            assertEquals(0f, positions.sum(), .0001f)
            assertTrue(positions.zipWithNext().all { (x, y) -> y - x > .095f })
        }
    }

    private fun stroke(open: Boolean = true, title: Boolean = false) =
        BookStroke(1L, 0L, open, title, 0f, 0f)

    @Test fun horizontalFlicksTurnOnePageInTheExpectedDirection() {
        for ((dx, expected) in listOf(-.12f to BookStroke.Action.NEXT, .12f to BookStroke.Action.PREVIOUS)) {
            val swipe = stroke()
            swipe.move(dx, .008f)
            assertEquals(expected, swipe.release(230L))
        }
        val jitter = stroke()
        jitter.move(.018f, 0f)
        assertEquals(BookStroke.Action.NONE, jitter.release(120L))
    }

    @Test fun slowHorizontalDragTurnsAndVerticalDragIsIgnored() {
        val longDrag = stroke()
        longDrag.move(.20f, .004f)
        assertEquals(BookStroke.Action.PREVIOUS, longDrag.release(1300L))
        val vertical = stroke()
        vertical.move(.01f, .21f)
        vertical.move(-.12f, 0f)
        assertEquals(BookStroke.Action.NONE, vertical.release(550L))
        val retract = stroke()
        retract.move(.20f, 0f)
        retract.move(.07f, 0f)
        assertEquals(BookStroke.Action.NONE, retract.release(800L))
    }

    @Test fun centreTapOpensButDragsDoNot() {
        assertEquals(BookStroke.Action.OPEN, stroke(false, true).release(200L))
        assertEquals(BookStroke.Action.NONE, stroke(false).release(200L))
        val drag = stroke(false, true)
        drag.move(.06f, 0f)
        assertEquals(BookStroke.Action.NONE, drag.release(150L))
    }

    @Test fun openPalmCrossingInEitherDirectionTurnsOnce() {
        for (step in listOf(20L, 45L, 70L)) {
            for (direction in listOf(1, -1)) {
                val hand = PalmSweep()
                val moves = (0..12).map {
                    hand.sample(direction * (.10f - it * .02f), -.12f, .45f, step * it)
                }.filterNot { it == BookStroke.Action.NONE }
                assertEquals(listOf(if (direction == 1) BookStroke.Action.NEXT else BookStroke.Action.PREVIOUS), moves)
            }
        }
    }

    @Test fun palmRejectsVerticalMotionLossAndOffBookMovement() {
        val hand = PalmSweep()
        for (i in 0..15) {
            assertEquals(BookStroke.Action.NONE, hand.sample(.04f, -.20f + .02f * i, .42f, i * 24L))
        }
        hand.reset()
        for (i in 0..10)
            assertEquals(BookStroke.Action.NONE, hand.sample(.39f - .02f * i, 0f, .44f, i * 36L))
        assertEquals(BookStroke.Action.NONE, hand.sample(-.08f, 0f, .44f, 510L))
        assertEquals(BookStroke.Action.NONE, hand.sample(.10f, 0f, .44f, 520L))
        assertEquals(BookStroke.Action.NONE, hand.sample(-.15f, -.7f, .4f, 530L))
    }

    @Test fun toolbarFollowsScaleAngleAndSavedGapWithinWindow() {
        fun height(zoom: Float, gap: Int) = toolbarY(true, zoom, 0f, .921f, -.391f, gap, false)
        val normal = height(1f, 3)
        assertTrue(normal in -.235f..-.190f)
        assertTrue(height(1.35f, 3) < normal)
        assertTrue(height(.75f, 3) > normal)
        assertEquals(normal - .09f, height(1f, 12), .0001f)
        assertTrue(toolbarY(true, 1.35f, 1f, 0f, 0f, 20, true) >= -.5f)
        assertTrue(toolbarY(false, 1f, 0f, 1f, 0f, 3, false) < -.17f)
    }

    @Test fun largestBookClearsToolbarAtClosestSetting() {
        val bounds = SpreadBounds(.25f, .267f, .057f, .16f).bounded()
        val front = .010f + 1.35f * BookSize.BASE * (.267f * .391f + .057f * .921f)
        val y = toolbarY(true, 1.35f, 0f, .921f, -.391f, 1, false, bounds)
        assertTrue(y + .062f <= -front - .0099f)
        assertEquals(.275f, SpreadBounds(halfDepth = 4f).bounded().halfDepth)
    }

    @Test fun snowReaderLeavesRoomForCaptionsAndWindowControls() {
        for (zoom in listOf(BookSize.MIN, 1f, BookSize.MAX)) {
            val left = snowCaptionX(zoom, .25f)
            assertTrue(left + .13f < -.25f * 1.77f * zoom)
            assertTrue(snowCaptionX(zoom, .31f) - .13f >= -.98f)
        }
        for (y in listOf(-.28f, -.39f, -.473f)) {
            assertTrue(snowOriginY(y) < 0f)
            assertTrue(y + snowOriginY(y) >= -.51f)
        }
    }

    @Test fun columnsReadRightToLeftAndKeepPunctuation() {
        val text = "第二天早上，我带着信走向街角的邮筒，"
        val columns = verticalColumns(text)
        assertEquals(text, columns.asReversed().joinToString(""))
        assertTrue(columns.all { it.length <= 6 && !it.startsWith("，") })
    }

    @Test fun invalidPinchCannotCollapseTheBook() {
        for (value in listOf(Float.NaN, Float.POSITIVE_INFINITY, 0f, -.1f))
            assertEquals(1.1f, BookSize.clamp(1.1f, value))
        assertEquals(.75f, BookSize.clamp(1f, .02f))
        assertEquals(1.35f, BookSize.clamp(1f, 3f))
        assertEquals(1.2f, BookSize.clamp(1f, 1.2f))
    }

    @Test fun coverAndSpreadFitTheReaderVolume() {
        val max = BookSize.MAX * BookSize.BASE
        assertTrue(.5f * max < 1.32f)
        assertTrue(.16f * max + .044f < .71f)
        assertEquals(0f, smooth(-.1f))
        assertEquals(1f, smooth(1.2f))
        assertTrue((0..100).map { smooth(it / 100f) }.zipWithNext().all { (a,b) -> b >= a })
    }

    @Test fun releaseSpikeDoesNotUndoShrinking() {
        val filter = PinchScale()
        var zoom = 1f
        // Two real updates, followed by the open-hand spike observed on PICO.
        for (delta in listOf(.89f, 1f, .8f, 1f, 5.823486f)) {
            zoom = BookSize.clamp(zoom, zoom * filter.advance(delta))
        }
        filter.reset()
        assertEquals(.75f, zoom)
        assertEquals(1f, filter.advance(1.12f))
        assertEquals(1.12f, filter.advance(1f))
        filter.advance(1.20f)
        filter.reset()
        assertEquals(1f, filter.advance(1f))
    }
}
