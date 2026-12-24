package com.rujuan.reader

import android.util.Log
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.dsl.DefaultStage
import com.pico.spatial.ui.foundation.dsl.Form
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope
import com.pico.spatial.ui.foundation.dsl.WindowContainer
import com.pico.spatial.ui.foundation.dsl.WindowContainerSize
import com.pico.spatial.ui.foundation.dsl.WorldScale
import com.pico.spatial.ui.platform.LengthUnit
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import com.pico.spatial.ui.platform.resize.CaptionBarType
import com.pico.spatial.ui.platform.resize.VolumeBasePanelType
import com.rujuan.reader.content.*

private const val SHELF = "Library"
private const val READER = "Reader"

fun mainApp(scope: SpatialAppScope) = readerApp(scope, ReadingSession())

internal fun readerApp(scope: SpatialAppScope, session: ReadingSession) = with(scope) {
    DefaultStage { PicoTheme { LibraryStage(session) } }
    // Both volumes use PICO's own persistent move / minimise / close bar.
    WindowContainer(SHELF, form = Form.Volumetric, properties = {
        defaultSize = WindowContainerSize(.91f, .64f, .72f, LengthUnit.Meters)
        defaultVolumeBasePanelType = VolumeBasePanelType.None
        defaultCaptionBarType = CaptionBarType.Default
        worldScale = WorldScale.Fixed
        enableMaterialBackground = false
    }) {
        PicoTheme { Bookshelf(session) }
        DisposableEffect(Unit) { onDispose { session.shelfClosed() } }
    }
    WindowContainer(READER, form = Form.Volumetric, properties = {
        // Leave a side margin for the caption at maximum book zoom.
        val width = if (session.performance != null) 1.96f else 1.32f
        defaultSize = WindowContainerSize(width, 1.24f, 1.25f, LengthUnit.Meters)
        defaultVolumeBasePanelType = VolumeBasePanelType.None
        defaultCaptionBarType = CaptionBarType.Default
        worldScale = WorldScale.Fixed
        enableMaterialBackground = false
    }) {
        val navigator = LocalSpatialNavigator.current
        PicoTheme { Reader(session) { navigator.closeWindowContainer(READER, READER) } }
        DisposableEffect(Unit) { onDispose { session.bookClosed() } }
    }
}

// The Stage spans the space between two clipped Volumetric windows. Only the
// travelling book lives here. The source and destination are in movable windows.
internal class ReadingSession(val performance: PlaybackFactory? = null, var featured: String? = null) {
    var immersive by mutableStateOf<(@Composable () -> Unit)?>(null)
    var window by mutableStateOf(SHELF)
        private set
    var space: Entity? = null
    var traveller: Binding? = null
    var selection: Edition? = null
    var start: Pose? = null

    suspend fun take(edition: Edition, copy: Entity): Boolean {
        val stage = space ?: return false
        if (edition.locked || window != SHELF) return false
        val flight = Binding(stage)
        flight.root.enabled = false
        try {
            flight.load(edition)
        } catch (cancelled: kotlinx.coroutines.CancellationException) {
            flight.root.destroy()
            throw cancelled
        } catch (e: Exception) {
            flight.root.destroy()
            Log.e(TAG, "Failed loading ${edition.id}", e)
            return false
        }
        traveller = flight
        val pose = copy.poseIn(stage)
        start = pose
        selection = edition
        pose.applyTo(flight.root)
        flight.root.enabled = true
        copy.enabled = false
        window = READER
        Log.i(TAG, "Take ${edition.id} from ${pose.position}")
        return true
    }

    fun windowResetForLaunch() { window = SHELF }

    fun shelfClosed() {
        if (window == SHELF) window = ""
    }

    fun bookClosed() {
        if (window != READER) return
        traveller?.root?.destroy()
        traveller = null
        immersive = null
        selection = null
        start = null
        window = SHELF
    }
}

@Composable
private fun LibraryStage(session: ReadingSession) {
    val navigator = LocalSpatialNavigator.current
    DisposableEffect(Unit) {
        session.windowResetForLaunch()
        onDispose {
            session.space?.destroy()
            session.space = null
            session.traveller = null
            navigator.closeWindowContainer(SHELF, SHELF)
            navigator.closeWindowContainer(READER, READER)
        }
    }
    SpatialView(initial = { content, _ ->
        val stage = Entity()
        session.space = stage
        content.addEntity(stage)
    })
    session.immersive?.invoke()
    LaunchedEffect(session.window) {
        when (session.window) {
            SHELF -> navigator.openWindowContainer(SHELF, SHELF, null)
            READER -> {
                navigator.closeWindowContainer(SHELF, SHELF)
                navigator.openWindowContainer(READER, READER, null)
            }
            else -> navigator.closeStage()
        }
    }
}
