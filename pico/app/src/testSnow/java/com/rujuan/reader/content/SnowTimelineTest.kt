package com.rujuan.reader.content

import com.rujuan.reader.content.WaitFor.*
import org.junit.Assert.*
import org.junit.Test

class SnowTimelineTest {
    @Test fun homecomingNeverCutsTheLineOrConsumesTwoTurns() {
        for (end in listOf(0, 2400, 7240, 9500)) {
            val c = SnowTimeline("reply",6000,0,false,end)
            if (end > 0) {
                c.advance(end - 1)
                assertFalse(c.turnPostcard())
                assertTrue(c.reading)
                c.advance(1)
            }
            assertTrue(c.turnPostcard())
            assertEquals(maxOf(end, TURN.at), c.ms)
            assertFalse(c.turnPostcard())
        }
    }

    @Test fun lateTapWaitsAtTheActualEndEvenBeyondTheSixSecondShot() {
        val c = SnowTimeline("reply",6000,0,false,7500)
        c.advance(12000)
        assertEquals(TURN,c.waiting)
        assertFalse(c.reading)
        assertFalse(c.complete)
        assertTrue(c.turnPostcard())
        assertTrue(c.complete)
    }

    @Test fun everyFloatingChoiceMatchesItsTapPosition() {
        for (i in 0..2) for (offset in listOf(-.012f,0f,.012f))
            assertEquals(i,SnowRow.index(SnowRow.x(i)+offset))
    }

    @Test fun longerNarrationEndsBeforeEnteringLettersAndVillage() {
        for ((spread, stop, readUntil) in listOf(
            Triple("seal", LETTER, 15807), Triple("cloud", VILLAGE, 8880)
        )) {
            val clock = SnowTimeline(spread, if (stop == LETTER) 14000 else 12000,
                lastShot = false, speechEndMs = readUntil)
            clock.advance(stop.at)
            assertNull(clock.waiting)
            assertTrue(clock.reading)
            clock.advance(30000)
            assertFalse(clock.reading)
            assertFalse(clock.complete)
            assertEquals(readUntil, clock.ms)
            assertTrue(clock.accept(stop))
            clock.advance(30000)
            assertTrue(clock.complete)
        }
    }

    @Test fun finalDraftDoesNotWaitForDeletedSlowAndGiveLines() {
        for (answer in listOf("nod","shake","touch","")) for (pattern in listOf("pine","moon","six","cut9")) {
            SnowTimeline("window",88000,49000,singlePick=true).run {
                stop(REPLY)
                if (answer.isEmpty()) advance(5000) else assertTrue(accept(REPLY,answer))
                assertEquals(answer,branchFor("window-52300"))
                stop(PICK)
                assertTrue(accept(PICK,pattern))
                assertFalse(accept(PICK,pattern))
                assertEquals(pattern,choice)
                advance(50000)
                assertTrue(complete)
                assertNull(waiting)
            }
        }
    }

    @Test fun greetingAndFinalReplyHaveSeparateReadWindowsOnReplay() {
        repeat(2) {
            val card=SnowTimeline("reply",25000,6000,false,20320)
            card.advance(10000)
            assertTrue(card.reading)
            card.advance(4320)
            assertFalse(card.reading)
            val last=SnowTimeline("reply",45000,25000,true,38620)
            assertTrue(last.openLetter(WORD))
            last.advance(11219)
            assertTrue(last.reading)
            last.advance(1)
            assertFalse(last.reading)
        }
    }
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
            confirm(RECEIVE)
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
                confirm(MOVE)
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
    @Test fun reachingTheEndOfOneShotDoesNotFoldItOrStartTheNextGate() {
        SnowTimeline("roof",10000,lastShot=false).run {
            advance(20000)
            assertTrue(complete)
            assertEquals(9500,poseMs)
            assertNull(waiting)
        }
        repeat(2) {
            SnowTimeline("roof",17000,10000,lastShot=false).run {
                assertEquals(10000,poseMs)
                confirm(CAT)
                advance(5000)
                assertTrue(complete)
            }
        }
        SnowTimeline("roof",25000,17000).run {
            advance(10000)
            assertTrue(complete)
            assertEquals(25000,poseMs)
        }
    }
    @Test fun mailboxPlaysAsOneIllustrationWithoutAForcedStop() {
        SnowTimeline("post",45000,29000).run {
            advance(12000)
            assertNull(waiting)
            assertEquals(41000,poseMs)
            advance(4000)
            assertTrue(complete)
            assertEquals(45000,poseMs)
        }
    }
    @Test fun directTurnToTheWindowAnswerWorksWithoutReplayingEarlierGates() {
        SnowTimeline("window",88000,49000).run {
            stop(REPLY)
            assertTrue(accept(REPLY,"nod"))
            assertEquals("nod",branchFor("window-52300"))
            confirm(SLOW)
            stop(PICK)
            assertTrue(accept(PICK,"moon"))
            confirm(GIVE)
            assertEquals("moon",branchFor("window-72260"))
            assertEquals("",branchFor("window-77640"))
            assertTrue(taps.isEmpty())
        }
    }
    @Test fun readingFinishesOnTheLetterPageAndSnowWaitsOnTheNextPage() {
        SnowTimeline("reply",25000,6000,lastShot=false,speechEndMs=27230).run {
            advance(19000)
            assertFalse(complete)
            assertEquals(24500,poseMs)
            advance(4000)
            assertTrue(complete)
            assertEquals(27230,ms)
            assertEquals(24500,poseMs)
        }
        SnowTimeline("reply",45000,25000).run {
            stop(WORD)
            advance(900000)
            assertFalse(snowing); assertEquals(27400,poseMs)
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
