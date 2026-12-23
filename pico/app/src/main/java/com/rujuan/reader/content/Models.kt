package com.rujuan.reader.content

import androidx.compose.runtime.withFrameNanos
import com.pico.spatial.core.coordinate.SpatialCoordinateSpaceConverter
import com.pico.spatial.core.ecs.ViewCoordinateSpace
import com.pico.spatial.ui.foundation.gesture.SpatialPointerInfo
import com.pico.spatial.core.ecs.CollisionComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.InteractableComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.PhysicsMaterialResource
import com.pico.spatial.core.ecs.resource.ShapeResource
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3

// Convert the captured pointer in view-local pixels to the stationary
// window's metres. Never measure against the turning book or its zoom.
internal fun SpatialCoordinateSpaceConverter.point(p: SpatialPointerInfo): Vector3 =
    convertPosition(Vector3(p.x, p.y, p.z), ViewCoordinateSpace.Local, localSpatialCoordinateSpace)

internal const val TAG = "Rujuan"
internal val Entity.transform get() = checkNotNull(components[TransformComponent::class.java])
internal fun Entity.child() = Entity().also { addChild(it) }
internal fun Entity.scale(value: Float) { transform.scaleVector = Vector3(value, value, value) }
internal fun Entity.target(size: Vector3) {
    components.set(InteractableComponent())
    components.set(CollisionComponent(
        collisionShape = listOf(ShapeResource.createBox(size)),
        physicsMaterial = PhysicsMaterialResource()
    ))
}

internal data class Pose(val position: Vector3, val orientation: Quat, val scale: Vector3) {
    fun applyTo(entity: Entity) {
        entity.transform.setPosition(position).setQuaternion(orientation).setScaleVector(scale)
    }

    fun towards(end: Pose, t: Float): Pose {
        val arc = 4 * t * (1 - t)
        return Pose(
            Vector3.lerp(position, end.position, t) + Vector3(0f, .072f * arc, 0f),
            Quat.slerp(orientation, end.orientation, t),
            Vector3.lerp(scale, end.scale, t)
        )
    }
}

internal fun Entity.poseIn(stage: Entity) = Pose(
    convertPositionTo(Vector3.ZERO, stage),
    convertRotationTo(Quat.identity(), stage),
    convertScaleTo(Vector3.ONE, stage)
)

// A Compose frame clock drives only short transitions. Entity transforms stay
// on the main thread and do not trigger recomposition for every animation frame.
internal suspend fun animateFor(millis: Long, update: (Float) -> Unit) {
    val start = withFrameNanos { it }
    do {
        val t = withFrameNanos { (it - start) / (millis * 1_000_000f) }.coerceAtMost(1f)
        update(t)
    } while (t < 1f)
}

// Cover, flyleaves and back all share the spread's real spine (x = 0).
// In authoring space the front points up. +90° about X stands it upright.
internal class Binding(parent: Entity) {
    val root = parent.child()
    private val hinge = root.child()
    private val front = hinge.child()
    private val spine = hinge.child().apply {
        transform.setPosition(Vector3(-.0025f, 0f, 0f))
            .setEulerAngles(EulerAngles(0f, 0f, 90f))
    }

    init { unfold(0f) }

    suspend fun load(edition: Edition) {
        val prefix = "asset://" + edition.asset("")
        spine.addChild(Entity.loadSuspend("${prefix}spine.glb"))
        hinge.addChild(Entity.loadSuspend("${prefix}back.glb"))
        front.addChild(Entity.loadSuspend("${prefix}cover.glb"))
    }

    fun unfold(progress: Float) {
        val lay = smooth(progress / .74f)
        val turn = smooth((progress - .28f) / .72f)
        hinge.transform.setPosition(Vector3(-.125f * (1 - turn), 0f, 0f))
            .setEulerAngles(EulerAngles(90f * (1 - lay), 0f, 0f))
        spine.enabled = turn < .01f
        front.transform.setEulerAngles(EulerAngles(0f, 0f, 180f * turn))
    }
}
