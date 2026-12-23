package com.rujuan.reader.content

import android.util.Log
import com.pico.spatial.core.ecs.Entity
import kotlinx.coroutines.*

/** Keep just one forward spread offstage. The caller owns the entity after take(). */
internal class SpreadPreload(private val scope: CoroutineScope) {
    private var target: String? = null
    private var loading: Job? = null
    private var model: Entity? = null

    fun prepare(path: String) {
        clear()
        target = path
        loading = scope.launch {
            try {
                val loaded = Entity.loadSuspend(path)
                if (!isActive) {
                    loaded.destroy()
                    return@launch
                }
                loaded.enabled = false
                model = loaded
                Log.i(TAG, "Spread ready $path")
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w(TAG, "Will retry spread when requested", e)
            }
        }
    }

    suspend fun take(path: String): Entity {
        if (path == target) loading?.join()
        val ready = if (path == target) model else null
        if (ready != null) model = null
        clear()
        return ready ?: Entity.loadSuspend(path)
    }

    fun clear() {
        target = null
        loading?.cancel()
        loading = null
        model?.destroy()
        model = null
    }
}
