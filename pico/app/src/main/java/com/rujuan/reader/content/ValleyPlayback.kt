package com.rujuan.reader.content

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import kotlin.math.atan2

/** The metre-scale hilltop belongs to the stage, outside the clipped book window. */
internal class ValleyPlayback(private val scope: CoroutineScope) {
    var stage: Entity? = null
    var activeHeadset: HMDTrackingProvider? = null
    private var pending: Job? = null
    private var playback: Job? = null
    private var valley: Entity? = null
    private var miniature: Entity? = null

    fun preload(path: String) {
        if (pending != null) return
        pending = scope.launch {
            try {
                val model = Entity.loadSuspend(path)
                if (!isActive) {
                    model.destroy()
                    return@launch
                }
                valley = model
                model.enabled = false
                Log.i(TAG, "Hilltop ready")
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w(TAG, "Hilltop unavailable, keeping paper spread", e)
            }
        }
    }

    fun present(path: String, page: Entity) {
        preload(path)
        miniature = page
        playback = scope.launch {
            try {
                pending?.join()
                val model = valley ?: return@launch
                val parent = stage ?: return@launch
                // Sample once. The ground stays fixed as the reader turns their head.
                val shared = activeHeadset
                val headset = shared ?: HMDTrackingProvider()
                val head = try {
                    if (shared == null) headset.start()
                    withTimeoutOrNull(1500) { headset.dataFlow.first().hmdPose }
                } finally {
                    if (shared == null) headset.stop()
                } ?: return@launch
                ensureActive()
                val forward = head.rotation.rotateVector(Vector3(0f, 0f, -1f))
                val yaw = Math.toDegrees(atan2(-forward.x, -forward.z).toDouble()).toFloat()
                val rotation = EulerAngles(0f, yaw, 0f).toQuat()
                // Authored eye in look-back-pano-v0.4, looking down the -Z axis.
                val eye = Vector3(0f, 5.61f, 2.4f)
                model.transform.setQuaternion(rotation)
                    .setPosition(head.position - rotation.rotateVector(eye))
                check(parent.addChild(model))
                model.enabled = true
                model.playScene()
                page.enabled = false
                Log.i(TAG, "Hilltop playing")
                delay(32_000)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w(TAG, "Returning to paper spread", e)
            } finally {
                // End on the still paper spread, as in the desktop epilogue.
                if (isActive) release()
            }
        }
    }

    fun leave(keepPending: Boolean = false) {
        playback?.cancel()
        playback = null
        if (!keepPending) release()
    }

    private fun release() {
        pending?.cancel()
        pending = null
        miniature?.enabled = true
        miniature = null
        valley?.destroy()
        valley = null
    }
}
