package com.rujuan.reader.content

import org.junit.Assert.*
import org.junit.Test

class WindowMusicTest {
    @Test fun holdTheSwellUntilTheChildAppears() {
        assertEquals(WindowCue.HOME, WindowCue.page("window-0"))
        assertTrue(WindowCue.HOME.continues(WindowCue.page("window-10")))
        assertNull(WindowCue.page("window-23"))
        assertTrue(WindowCue.KNOCK.gain(12000) > WindowCue.KNOCK.gain(15500))
        assertEquals(0f, WindowCue.KNOCK.gain(16000), .001f)
        val face = WindowCue.page("window-40")!!
        assertEquals(15700, face.offset)
        assertTrue(face.gain(16000) > 0)
        assertTrue(face.continues(WindowCue.page("window-49")))
        assertFalse(WindowCue.GIFT.continues(WindowCue.page("reply-0")))
        assertFalse(face.continues(WindowCue.page("window-23")))
        assertNull(WindowCue.page("post-0"))
    }
}
