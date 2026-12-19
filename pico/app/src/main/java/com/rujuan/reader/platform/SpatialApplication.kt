package com.rujuan.reader.platform

import android.app.Application
import com.pico.spatial.ui.foundation.dsl.launch
import com.rujuan.reader.mainApp

class SpatialApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        launch(::mainApp)
    }
}
