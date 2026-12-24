package com.rujuan.reader.content

import com.rujuan.reader.content.WaitFor.*
import org.junit.Assert.*
import org.junit.Test

class LetterTest {
    @Test fun lettersStayInTheRoomAcrossTheirOwnShotsOnly() {
        assertEquals(LetterFace.WISH,LetterFace.onPick(SOCK))
        assertEquals(LetterFace.ENVELOPE,LetterFace.onPick(LETTER))
        assertEquals(LetterFace.POSTCARD,LetterFace.onPick(TURN))
        assertTrue(LetterFace.canContinue("seal-0","seal-14"))
        assertTrue(LetterFace.canContinue("seal-14","seal-46"))
        assertFalse(LetterFace.canContinue("seal-46","cloud-0"))
        assertTrue(LetterFace.canContinue("reply-0","reply-6"))
        assertTrue(LetterFace.canContinue("reply-6","reply-25"))
        assertFalse(LetterFace.canContinue("reply-25","reply-0"))
        assertEquals(LetterFace.REPLY,LetterFace.onEntry("reply-25"))
        assertNull(LetterFace.onEntry("reply-0"))
    }

    @Test fun arrivalAndSignaturesDoNotTriggerSnow() {
        for (pending in listOf(null,SEAL,LETTER,TREE)) {
            val clock = SnowTimeline("reply",45000,25000)
            assertFalse(clock.openLetter(pending))
            clock.advance(60000)
            assertFalse(clock.snowing)
            assertEquals(WORD,clock.waiting)
            assertTrue(clock.accept(WORD))
            assertTrue(clock.snowing)
        }
        val clock = SnowTimeline("seal",55000,46000)
        assertTrue(clock.openLetter(SEAL))
        assertFalse(clock.snowing)
        assertNull(clock.waiting)
    }

    @Test fun tapThePrintedWordOnceThenDragFromTheStationaryLetter() {
        val main = SnowTimeline("reply",45000,25000)
        assertTrue(main.openLetter(WORD))
        assertTrue(main.snowing)
        assertFalse(main.accept(WORD))
        val tree = pulledTree(1250)
        assertEquals(TREE.at + 1250,tree.ms)
        for (gate in listOf(ROCK,AGAIN,FIT,LIGHT)) {
            tree.advance(30000)
            assertEquals(gate,tree.waiting)
            assertTrue(tree.accept(gate))
            main.advance(5000)
            assertTrue(main.snowing)
        }
        tree.advance(30000)
        assertTrue(tree.complete)
        assertTrue(main.complete)
        assertEquals(TREE.at,pulledTree(0).ms)
    }

    @Test fun letterUsesCurrentWordsWithoutSpoilingTheNarratorsNextLine() {
        fun line(start: Int,text: String) = Cue("孩子",text,start,start+1)
        val score = mapOf(
            "seal" to listOf(line(16380,"你好"),line(29340,"小字"),line(42470,"旁白")),
            "cloud" to listOf(line(23800,"亲爱的圣诞老人，"),
                Cue("成人","这句不能印在信纸上",30000,32000,"extra-0123456789abcdef")),
            "window" to listOf(line(1000,"请下雪。")),
            "reply" to listOf(line(7730,"亲爱的，"),line(15700,"把最喜欢的东西送给你。"),
                line(19000,"圣诞快乐！"),line(20370,"请回信。"),line(24200,"旧稿末段"),line(36100,"收到了。")))
        val copy = LetterCopy.read(score)
        assertEquals("你好",copy.invitation)
        assertEquals("小字",copy.finePrint)
        assertEquals("亲爱的圣诞老人，请下雪。",copy.wish)
        assertEquals("亲爱的，把",copy.intro)
        assertEquals("最喜欢的东西",copy.word)
        assertEquals("送给你。圣诞快乐！",copy.ending)
        val changed = LetterCopy.read(score + ("reply" to listOf(line(15700,"送你一片小雪花"))))
        assertEquals("送你一片小雪花",changed.intro+changed.word+changed.ending)
        assertTrue(changed.word.isNotBlank())
        val moved = LetterCopy.read(score + ("cloud" to listOf(Cue("孩子","新愿望。",41000,42000,sourceStart=23800))))
        assertEquals("新愿望。请下雪。",moved.wish)
        val empty = LetterCopy.read(score.mapValues { emptyList<Cue>() })
        assertTrue(empty.word.isNotBlank())
        assertTrue(empty.wish.isEmpty())
    }
}
