package com.rujuan.reader.content

import android.content.res.AssetManager
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.util.Log

// Positions in the two standalone WAVs. A long interaction may outlast
// the lead-in. Hold just before the swell until the child appears.
internal enum class WindowCue(val asset: String, val offset: Int) {
    HOME("home", 0), KNOCK("meeting", 0),
    FACE("meeting", 15700), GIFT("meeting", 24700);

    fun continues(next: WindowCue?) = when (this) {
        HOME -> next == HOME
        FACE -> next == GIFT
        else -> false
    }

    fun gain(position: Int): Float = when (this) {
        HOME -> .75f
        KNOCK -> .68f * ((FACE.offset - position) / 900f).coerceIn(0f, 1f)
        FACE, GIFT -> .56f
    }

    companion object {
        fun page(id: String) = when (id) {
            "window-0", "window-10" -> HOME
            "window-40" -> FACE
            "window-49" -> GIFT
            else -> null
        }
    }
}

internal class WindowMusic(private val assets: AssetManager, private val voice: Narration) {
    private var player: MediaPlayer? = null
    private var cue: WindowCue? = null
    private var ready = false
    private var active = false
    private var duck = 1f
    private var lastGain = -1f
    private var elapsed = 0

    fun enter(page: String) {
        val next = WindowCue.page(page) ?: return stop()
        if (cue?.continues(next) == true) {
            cue = next
        } else play(next)
    }

    fun leave(next: String?) {
        if (next == null || cue?.continues(WindowCue.page(next)) != true ||
            next == "window-0") stop() else resume(false)
    }

    fun play(next: WindowCue) {
        stop()
        cue = next
        val audio = MediaPlayer()
        player = audio
        try {
            audio.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
            assets.openFd("${PREFIX}music/${next.asset}.wav").use {
                audio.setDataSource(it.fileDescriptor, it.startOffset, it.length)
            }
            audio.isLooping = next == WindowCue.HOME
            audio.setOnErrorListener { item, code, detail ->
                Log.w(TAG, "Window music $code/$detail")
                if (player === item) stop()
                true
            }
            audio.setOnCompletionListener { if (player === it) stop() }
            audio.setOnPreparedListener { item ->
                if (player !== item) return@setOnPreparedListener
                if (next.offset > 0) {
                    item.setOnSeekCompleteListener { startReady(it) }
                    item.seekTo(next.offset.toLong(), MediaPlayer.SEEK_CLOSEST)
                } else startReady(item)
            }
            audio.prepareAsync()
        } catch (e: Exception) {
            Log.w(TAG, "Window music unavailable", e)
            stop()
        }
    }

    private fun startReady(item: MediaPlayer) {
        if (player !== item) return
        ready = true
        resume(active)
    }

    fun resume(value: Boolean) {
        active = value
        val audio = player ?: return
        if (!ready) return
        if (!active) {
            if (audio.isPlaying) audio.pause()
        } else {
            update(50)
            if (player === audio) audio.start()
        }
    }

    fun update(dt: Int) {
        val audio = player ?: return
        val section = cue ?: return
        if (!ready || !active) return
        elapsed += dt
        if (elapsed < 40 && !(voice.muted && lastGain > 0f)) return
        elapsed = 0
        val level = section.gain(audio.currentPosition)
        if (level == 0f) {
            // Remember that the lead-in finished even if the reader stays
            // on the knock page. Do not replay its last bars on the stool page.
            stop()
            cue = section
            return
        }
        val speaking = voice.cue != null && !voice.captionOnly && !voice.failed
        duck = if (speaking) maxOf(.34f, duck - .22f) else minOf(1f, duck + .08f)
        val gain = if (voice.muted) 0f else level * duck
        if (lastGain != gain) {
            audio.setVolume(gain, gain)
            lastGain = gain
        }
    }

    fun stop() {
        val old = player
        player = null
        old?.release()
        ready = false
        lastGain = -1f
        cue = null
    }
}
