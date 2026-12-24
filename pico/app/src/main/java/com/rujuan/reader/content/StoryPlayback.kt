package com.rujuan.reader.content

import android.content.Context
import androidx.compose.runtime.Composable
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.Vector3
import com.rujuan.reader.ReadingSession
import kotlinx.coroutines.CoroutineScope

internal typealias PlaybackFactory = (BookReader, ReadingSession, CoroutineScope, Context) -> StoryPlayback

/** An edition can own the scene clock and add interactions to the standard book. */
internal interface StoryPlayback {
    fun resumed(value: Boolean)
    fun adjusting(value: Boolean)
    fun enter(page: Page, model: Entity)
    fun leave(next: Page? = null)
    fun replay()
    fun touch(position: Vector3)
    fun drag(from: Vector3, to: Vector3): Boolean
    fun dispose()
    @Composable fun Controls()
}

