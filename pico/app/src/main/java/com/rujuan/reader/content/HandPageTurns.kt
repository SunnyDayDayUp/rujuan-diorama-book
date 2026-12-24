package com.rujuan.reader.content

import android.content.Context
import android.content.pm.PackageManager
import android.os.SystemClock
import android.util.Log
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.currentStateAsState
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.hand.HandJoint.Index
import com.pico.spatial.tracking.hand.HandPose
import com.pico.spatial.tracking.hand.HandTrackingProvider
import com.pico.spatial.tracking.hmd.HMDTrackingProvider
import com.rujuan.reader.ReadingSession

private const val HAND_PERMISSION = "com.picovr.permission.HAND_TRACKING"

// Request on the first cover, before starting narration. Permission is optional.
// No camera, gaze or microphone data is requested. Samples live only in memory.
@Composable
internal fun HandPageTurns(reader: BookReader, lifecycle: Lifecycle, session: ReadingSession) {
    val context = LocalContext.current
    val state by lifecycle.currentStateAsState()
    val active = state.isAtLeast(Lifecycle.State.RESUMED)
    val settings = remember { context.getSharedPreferences("reading", Context.MODE_PRIVATE) }
    var allowed by remember { mutableStateOf(false) }
    val request = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        allowed = it
        Log.i(TAG, "Hand permission granted=$it")
    }
    LaunchedEffect(active, reader.busy, reader.index) {
        if (!active || reader.busy) return@LaunchedEffect
        allowed = ContextCompat.checkSelfPermission(context, HAND_PERMISSION) ==
            PackageManager.PERMISSION_GRANTED
        if (!allowed && session.performance == null && reader.index < 0 && !settings.getBoolean("askedForHands", false)) {
            settings.edit().putBoolean("askedForHands", true).apply()
            request.launch(HAND_PERMISSION)
        }
    }

    if (!active || !allowed || reader.index < 0 || reader.adjusting) return
    LaunchedEffect(reader) {
        val hands = HandTrackingProvider()
        val headset = HMDTrackingProvider()
        val left = PalmSweep()
        val right = PalmSweep()
        try {
            val handState = hands.start()
            val headState = headset.start()
            reader.valley.activeHeadset = headset
            Log.i(TAG, "Page turns hands=$handState headset=$headState")
            hands.dataFlow.collect { data ->
                val ms = SystemClock.uptimeMillis()
                // Some runtimes supply a zero-filled skeleton for an absent hand.
                // It must neither block the other hand as a pinch nor enter a sweep.
                val leftPose = data.left.tracked()
                val rightPose = data.right.tracked()
                if (!reader.acceptsSweep(ms) ||
                    (leftPose != null && (data.leftPinch?.pinchValue ?: 0f) > .35f) ||
                    (rightPose != null && (data.rightPinch?.pinchValue ?: 0f) > .35f) ||
                    leftPose.isPinching() || rightPose.isPinching()) {
                    left.reset()
                    right.reset()
                    return@collect
                }
                if (leftPose == null && rightPose == null) {
                    left.reset()
                    right.reset()
                    return@collect
                }
                reader.handsAvailable = true
                // Tracking poses are in Stage space. Null here would select
                // the Volumetric window's independent scene, not the Stage.
                val stage = session.space ?: return@collect
                val head = headset.latestData.hmdPose
                val eye = reader.origin.convertPositionFrom(head.position, stage)
                val book = reader.origin.convertPositionTo(Vector3.ZERO, stage) - head.position
                val forward = head.rotation.rotateVector(Vector3(0f, 0f, -1f))
                // Ignore gestures made while looking away or behind the book.
                if (eye.z < .15f || Vector3.dot(forward, book) < .74f * book.length()) {
                    left.reset()
                    right.reset()
                    return@collect
                }
                fun check(pose: HandPose?, sweep: PalmSweep): BookStroke.Action {
                    if (pose == null) {
                        sweep.reset()
                        return BookStroke.Action.NONE
                    }
                    val palm = reader.origin.convertPositionFrom(pose[Index.PALM].position, stage)
                    // Align the stroke with the movable reader, independent of the
                    // book's rotation and zoom. The hand can be closer than the page.
                    val fraction = palm.z / eye.z
                    return sweep.sample(palm.x - eye.x * fraction, palm.y - eye.y * fraction,
                        eye.z - palm.z, ms)
                }
                val action = check(rightPose, right)
                reader.sweep(if (action == BookStroke.Action.NONE) check(leftPose, left) else action)
            }
        } catch (e: SecurityException) {
            Log.w(TAG, "Hand tracking permission unavailable", e)
        } finally {
            reader.handsAvailable = false
            hands.stop()
            reader.valley.activeHeadset = null
            headset.stop()
        }
    }
}

private fun HandPose?.tracked() = this?.takeIf {
    (it[Index.MIDDLE_TIP].position - it[Index.WRIST].position).length() in 0.035f..0.29f
}

private fun HandPose?.isPinching() = this != null &&
    (this[Index.INDEX_TIP].position - this[Index.THUMB_TIP].position).length() < .032f
