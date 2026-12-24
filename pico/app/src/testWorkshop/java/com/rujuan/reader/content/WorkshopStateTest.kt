package com.rujuan.reader.content

import org.junit.Assert.*
import org.junit.Test

class WorkshopStateTest {
    private fun WorkshopState.run(vararg keys: String) = keys.fold(this) { s,k -> s.act(k) }
    private val desk = WorkshopState().run("go","lodge")
    private val recipe = desk.run("wish","clip")
    private val tear = recipe.run("paper","cloud","wind","fold")
    private val dress = tear.run("pine","open","mirror")

    @Test fun dressAllKeepsChosenColoursAndAllowsRemoval() {
        val picked = dress.act("style:coat")
        val dressed = picked.act("dressAll")
        assertEquals(clothes.keys, dressed.worn)
        assertEquals(picked.outfit, dressed.outfit)
        assertEquals(Beat.DRESS, dressed.run("boots","raise").beat)
        assertEquals(Beat.HAND, dressed.run("boots","dressAll","raise").beat)
    }

    @Test fun onlySelectedCabinOpens() {
        assertEquals(WorkshopState(),WorkshopState().act("lodge"))
        assertEquals(Beat.VILLAGE,WorkshopState().run("go","wish").beat)
        assertEquals(Beat.MAIL,desk.beat)
    }

    @Test fun anyStackCanReachTheSameLetter() {
        for (k in WorkshopState.stacks) {
            val side = desk.act(k)
            assertTrue(side.branch in setOf("dog","fish"))
            assertEquals("",side.act("putBack").branch)
            assertEquals(Beat.LETTER,side.run("putBack",k).beat)
        }
        assertEquals(Beat.RECIPE,recipe.beat)
    }

    @Test fun fireResultsAndRemoval() {
        assertEquals("warm",recipe.run("fire","cloud").outcome)
        assertEquals("boat",recipe.run("paper","fire").outcome)
        val bird = recipe.run("fire","wind","paper")
        assertEquals("bird",bird.outcome)
        assertEquals(bird,bird.act("cloud"))
        assertEquals(Beat.CRYSTAL,bird.run("fire","cloud").beat)
        assertEquals("rain",recipe.run("cloud","wind","wind").outcome)
    }

    @Test fun allOrdersStopAtIceBeforeSnow() {
        val valid = ingredients.keys - "fire"
        for (a in valid) for (b in valid - a) {
            val order = recipe.run(a,b,(valid-a-b).single())
            assertEquals(Beat.CRYSTAL,order.beat)
            assertEquals("",order.pattern)
            assertEquals(order,order.act("open"))
            assertEquals(Beat.TEAR,order.act("fold").beat)
        }
    }

    @Test fun everyTearCanBeRemadeOrCarried() {
        for (p in cuts.keys + WorkshopState.freeCuts) {
            val snow = tear.run(p,"open")
            assertEquals(Beat.SNOW,snow.beat)
            assertEquals(tear,snow.act("again"))
            assertEquals(p,snow.act("mirror").pattern)
        }
    }

    @Test fun everyCombinationOfEightPiecesAndUndo() {
        assertEquals(Beat.DRESS,dress.beat)
        for (mask in 0..255) {
            val keys = clothes.keys.filterIndexed { i,_ -> mask and (1 shl i) != 0 }
            val s = dress.run(*keys.toTypedArray())
            assertEquals(keys.toSet(), s.worn)
            for (k in clothes.keys) assertEquals(s,s.run(k,k))
            assertEquals(if (mask == 255) Beat.HAND else Beat.DRESS,s.act("raise").beat)
        }
    }

    @Test fun chooseFinishesAndKeepMittens() {
        val chosen = dress.run("style:hat","style:hat","style:coat","style:glasses")
        assertEquals(setOf("hat","coat","glasses"),chosen.worn)
        assertEquals(2,chosen.outfit.selection("hat"))
        assertEquals(0,chosen.act("style:hat").outfit.selection("hat"))
        assertEquals(chosen,chosen.act("style:gloves"))
        assertEquals(chosen,chosen.run("coat","coat"))
        val ready = chosen.run(*(clothes.keys-chosen.worn).toTypedArray())
        val outside = ready.run("raise","turn","leave")
        assertEquals(Beat.STREET,outside.beat)
        assertEquals(chosen.outfit,outside.outfit)
        assertEquals(outside,outside.act("style:glasses"))
        assertEquals(Outfit(),outside.act("replay").outfit)
    }

    @Test fun departureNeedsMirrorAndHand() {
        val full = dress.run(*clothes.keys.reversed().toTypedArray())
        val hand = full.act("raise")
        assertEquals(hand,hand.act("leave"))
        val street = hand.run("turn","turn","leave")
        assertEquals(Beat.STREET,street.beat)
        assertEquals("pine",street.pattern)
        assertEquals(WorkshopState(),street.act("replay"))
    }
}
