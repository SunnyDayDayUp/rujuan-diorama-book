package com.rujuan.reader.content

import android.content.res.AssetManager
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.util.Log
import androidx.compose.runtime.*
import kotlinx.coroutines.*

// One player per active page. Muting keeps its clock running, so changing
// between narration and vertical text never seeks or restarts a sentence.
internal class Narration(private val assets: AssetManager, private val scope: CoroutineScope) {
    var muted by mutableStateOf(false)
        private set
    var cue by mutableStateOf<Cue?>(null)
        private set
    private var ended = false
    var failed by mutableStateOf(false)
        private set
    private var player: MediaPlayer? = null
    private var clock: Job? = null
    private var ready = false
    private var resumed = false

    fun setResumed(value: Boolean) {
        resumed = value
        val audio = player ?: return
        if (!ready || ended) return
        if (value) audio.start() else if (audio.isPlaying) audio.pause()
    }

    fun toggle() {
        muted = !muted
        if (ready) volume()
        Log.i(TAG, "Narration muted=$muted")
    }

    private fun volume() {
        val gain = if (muted) 0f else 1f
        player?.setVolume(gain, gain)
    }

    // A timed interactive edition plays one phrase at a time. The page owns
    // the caption lifetime, even when speech finishes slightly earlier.
    fun phrase(line: Cue?, path: String?, offset: Int = 0) {
        stop()
        cue = line
        if (line == null || path == null) return
        val audio = MediaPlayer()
        player = audio
        try {
            assets.openFd(path).use { audio.setDataSource(it.fileDescriptor, it.startOffset, it.length) }
            audio.setOnErrorListener { item, _, _ ->
                if (player === item) { failed = true; ready = false }
                true
            }
            audio.setOnCompletionListener { if (player === it) ended = true }
            audio.setOnPreparedListener {
                if (player !== it) return@setOnPreparedListener
                ready = true
                volume()
                if (offset >= it.duration) ended = true
                else {
                    if (offset > 90) it.seekTo(offset)
                    if (resumed) it.start()
                }
            }
            audio.prepareAsync()
        } catch (e: Exception) {
            Log.w(TAG, "Phrase unavailable: $path", e)
            stop()
            failed = true
            cue = line
        }
    }

    fun play(page: Page) {
        stop()
        if (page.cues.isEmpty()) return
        val audio = MediaPlayer()
        player = audio
        try {
            audio.setAudioAttributes(AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
            assets.openFd(page.audio).use {
                audio.setDataSource(it.fileDescriptor, it.startOffset, it.length)
            }
            audio.setOnCompletionListener {
                if (player === it) {
                    clock?.cancel()
                    cue = null
                    ended = true
                }
            }
            audio.setOnErrorListener { media, code, detail ->
                if (player === media) fallback(page, "MediaPlayer $code/$detail")
                true
            }
            audio.setOnPreparedListener { media ->
                if (player !== media) return@setOnPreparedListener
                ready = true
                volume()
                if (resumed) media.start()
                Log.i(TAG, "Narration ${page.id} duration=${media.duration} muted=$muted resumed=$resumed")
                clock = scope.launch {
                    while (isActive && player === media && !ended) {
                        val position = media.currentPosition
                        cue = page.cues.lastOrNull { position in it.start until it.end }
                        delay(90)
                    }
                }
            }
            audio.prepareAsync()
        } catch (e: Exception) {
            fallback(page, e.message.orEmpty())
        }
    }

    // A decoder failure should not take the spoken text away from the reader.
    private fun fallback(page: Page, reason: String) {
        Log.w(TAG, "Narration unavailable: $reason")
        stop()
        failed = true
        clock = scope.launch {
            var position = 0
            while (position < page.cues.last().end) {
                if (resumed) {
                    cue = page.cues.lastOrNull { position in it.start until it.end }
                    position += 100
                }
                delay(100)
            }
            cue = null
            ended = true
        }
    }

    fun stop() {
        clock?.cancel()
        clock = null
        val old = player
        player = null
        old?.release()
        ready = false
        cue = null
        ended = false
        failed = false
    }
}
