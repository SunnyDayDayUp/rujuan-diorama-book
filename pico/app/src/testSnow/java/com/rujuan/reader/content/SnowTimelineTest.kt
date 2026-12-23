package com.rujuan.reader.content

import com.rujuan.reader.content.WaitFor.*
import org.junit.Assert.*
import org.junit.Test

class SnowTimelineTest {
    private fun SnowTimeline.stop(gate: WaitFor) {
        advance(99999)
        assertEquals(gate,waiting)
        assertFalse(complete)
    }
    private fun SnowTimeline.confirm(gate: WaitFor) {
        stop(gate)
        assertTrue(accept(gate))
        assertFalse(accept(gate))
    }
    @Test fun automaticCatDoesNotBlockTheFirstStory() {
        val clock=SnowTimeline("roof",25000)
        clock.stop(CAT)
        clock.advance(1750)
        clock.advance(25000)
        assertTrue(clock.complete)
    }
    @Test fun hideLetterAndActuallyDropPostcard() {
        SnowTimeline("sock",35000).run {
            confirm(ERASE); confirm(SOCK)
            advance(40000); assertTrue(complete)
        }
        SnowTimeline("post",45000).run {
            confirm(RECEIVE); confirm(MAIL)
            advance(45000); assertTrue(complete)
        }
    }
    @Test fun doNotLeaveForWorkOnAnyOtherClick() {
        SnowTimeline("seal",55000).run {
            stop(LETTER)
            assertFalse(accept(SEAL))
            assertTrue(accept(LETTER))
            stop(SEAL)
            advance(90000)
            assertFalse(complete)
            assertTrue(accept(SEAL))
        }
        SnowTimeline("cloud",110000).run {
            confirm(VILLAGE)
            advance(120000); assertTrue(complete)
        }
    }
    @Test fun keepTheTwoIntervalsAndChooseExactlyOneAnswer() {
        for (branch in listOf("nod","shake","touch","")) {
            SnowTimeline("window",88000).run {
                stop(KNOCK)
                assertTrue(accept(KNOCK)); assertFalse(accept(KNOCK))
                advance(280); assertTrue(accept(KNOCK))
                advance(740); assertTrue(accept(KNOCK))
                assertEquals(listOf(0,280,1020),taps)
                confirm(MOVE); confirm(WEDGE)
                stop(REPLY)
                if (branch.isEmpty()) advance(5000) else assertTrue(accept(REPLY,branch))
                assertEquals(branch,answer)
                assertFalse(accept(REPLY,"shake"))
                confirm(SLOW)
                stop(PICK); assertFalse(accept(PICK,"fire")); assertTrue(accept(PICK,"cut21"))
                confirm(GIVE)
                assertEquals("cut21",choice)
                advance(40000); assertTrue(complete)
            }
        }
    }
    @Test fun blueLinesStayDryUntilTheReaderTouchesTheWords() {
        SnowTimeline("reply",45000).run {
            confirm(TURN); stop(WORD)
            advance(900000)
            assertFalse(snowing); assertEquals(24400,poseMs)
            assertFalse(accept(TURN)); assertFalse(snowing)
            assertTrue(accept(WORD)); assertTrue(snowing)
            advance(1700); assertEquals(ms,poseMs)
            advance(45000); assertTrue(complete)
        }
    }
    @Test fun starWaitsForTheWedgeAndOneFinalPress() {
        SnowTimeline("tree-extra",12000).run {
            confirm(TREE); confirm(ROCK); confirm(AGAIN)
            stop(FIT); assertFalse(accept(LIGHT))
            assertTrue(accept(FIT)); confirm(LIGHT)
            advance(5000); assertTrue(complete)
        }
    }
}
