package com.rujuan.reader.content

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import kotlinx.coroutines.delay
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pico.spatial.ui.design.*
import com.pico.spatial.ui.foundation.material.backgroundMaterial
import com.pico.spatial.ui.platform.Material
import com.rujuan.reader.R
import kotlin.math.roundToInt

@Composable
internal fun Glass(content: @Composable ColumnScope.() -> Unit) {
    Column(
        Modifier.clip(RoundedCornerShape(40.dp))
            .backgroundMaterial(enable = true, style = Material.Regular)
            .padding(horizontal = 24.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        content = content
    )
}

@Composable
private fun Command(icon: Int, label: String, enabled: Boolean, run: () -> Unit) {
    IconButton(onClick = run, enabled = enabled) {
        Icon(painter = painterResource(icon), contentDescription = label)
    }
}

private fun vertical(text: String) = text.map {
    when (it) {
        '…' -> '⋮'
        '—' -> '︱'
        '“' -> '﹁'
        '”' -> '﹂'
        else -> it
    }
}.joinToString("\n")

@Composable
internal fun SpokenText(narration: Narration) {
    VerticalCaption(if (narration.muted || narration.failed || narration.captionOnly) narration.cue else null)
}

@Composable
internal fun VerticalCaption(cue: Cue?) {
    // Keep a stable attachment footprint so line changes never move the panel.
    Box(Modifier.size(218.dp, 206.dp), contentAlignment = Alignment.Center) {
        if (cue != null) {
            // Page long subtitles without splitting the take or restarting its audio.
            val sheets = remember(cue) {
                verticalColumns(cue.text.replace('\n',' ')).asReversed().chunked(4)
            }
            val sheet = remember(cue) { mutableIntStateOf(0) }
            if (sheets.size > 1) LaunchedEffect(cue) {
                val interval = (cue.end - cue.start).toLong() / sheets.size
                for (i in 1 until sheets.size) {
                    delay(interval)
                    sheet.intValue = i
                }
            }
            Row(
                Modifier.clip(RoundedCornerShape(24.dp))
                    .backgroundMaterial(enable = true, style = Material.Regular)
                    .padding(horizontal = 17.dp, vertical = 13.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.Top
            ) {
                for (line in sheets.getOrNull(sheet.intValue).orEmpty().asReversed()) {
                    Text(vertical(line), textAlign = TextAlign.Center,
                        style = PicoTheme.typography.titleMedium.copy(fontSize = 23.sp, lineHeight = 28.sp))
                }
                Text(vertical(cue.speaker), color = PicoTheme.colorScheme.labelSecondary,
                    style = PicoTheme.typography.bodyMedium.copy(fontSize = 16.sp, lineHeight = 21.sp))
            }
        }
    }
}

@Composable
internal fun BookControls(reader: BookReader, returnToShelf: () -> Unit) {
    val stage = reader.stageControls
    if (stage != null) {
        stage()
        return
    }
    val index = reader.index
    val size = reader.zoom
    val voice = reader.narration
    Glass {
        // Keep the printed sentence visible regardless of audio or the page loader.
        if (index >= 0) {
            Text(reader.pages[index].text, textAlign = TextAlign.Center,
                style = PicoTheme.typography.titleMedium)
        }
        when {
            reader.error -> Button(onClick = reader::retry) { Text("载入失败，点此重试") }
            reader.busy -> Text("正在翻动书页…")
            reader.adjusting -> Adjustments(reader)
            else -> {
                reader.performance?.Controls()
                if (index < 0) {
                    Text(if (voice.muted) "轻点书名展开 · 静音时显示竖排字幕" else "轻点书名展开 · 双手拉伸缩放")
                } else if (index == 0 && reader.performance == null) {
                    Text(if (reader.handsAvailable) "向左挥手翻下页 · 向右挥手回上页"
                        else "捏住书页左划翻下页 · 右划回上页", style = PicoTheme.typography.bodyMedium)
                }
                Row(verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (index >= 0) {
                        Command(R.drawable.ic_arrow_left, "上一页", index > 0) { reader.go(index - 1) }
                        Text("${index + 1} / ${reader.pages.size}")
                        Command(R.drawable.ic_arrow_right, "下一页", index < reader.pages.lastIndex) {
                            reader.go(index + 1)
                        }
                        Spacer(Modifier.width(8.dp))
                    }
                    Command(R.drawable.ic_minus, "缩小", size > BookSize.MIN) { reader.resize(size - .1f) }
                    Button(onClick = { reader.resize(1f) }) { Text("${(size * 100).roundToInt()}%") }
                    Command(R.drawable.ic_plus, "放大", size < BookSize.MAX) { reader.resize(size + .1f) }
                    Button(onClick = reader::toggleAdjust) { Text("调整") }
                    if (index < 0 || reader.performance != null || reader.pages[index].cues.isNotEmpty()) {
                        Command(if (voice.muted) R.drawable.ic_microphone_off else R.drawable.ic_microphone,
                            if (voice.muted) "开启旁白" else "静音并显示竖排字幕", !voice.failed, voice::toggle)
                        if (index < 0) Text(if (voice.muted) "静音" else "旁白")
                        if (index >= 0) {
                            Button(onClick = { reader.performance?.replay() ?: voice.play(reader.pages[index]) }) { Text("重播") }
                        }
                    }
                    if (index >= 0) Button(onClick = reader::closeCover) { Text("合书") }
                    else Button(onClick = returnToShelf) { Text("回书柜") }
                }
            }
        }
    }
}

@Composable
private fun Setting(label: String, value: Float, range: ClosedFloatingPointRange<Float>,
                    unit: String, onChange: (Float) -> Unit, onFinish: () -> Unit) {
    Text(label)
    Slider(
        value = value, valueRange = range, onValueChange = onChange,
        onValueChangeFinished = onFinish,
        modifier = Modifier.width(222.dp).semantics { contentDescription = label }
    )
    Text("${value.roundToInt()}$unit", modifier = Modifier.width(72.dp),
        textAlign = TextAlign.Center, style = PicoTheme.typography.bodyMedium)
}

@Composable
private fun Adjustments(reader: BookReader) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Setting("左右", reader.yaw, -180f..180f, "°",
            { reader.setAngles(it.roundToInt().toFloat(), reader.pitch) }, reader::placeToolbar)
        Setting("俯仰", reader.pitch, -180f..180f, "°",
            { reader.setAngles(reader.yaw, it.roundToInt().toFloat()) }, reader::placeToolbar)
    }
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Setting("工具条间距", reader.gapCm.toFloat(), 1f..20f, " cm",
            { reader.changeGap(it.roundToInt()) }, reader::saveGap)
        Button(onClick = {
            reader.setAngles(0f, 0f)
            reader.placeToolbar()
        }) { Text("回正") }
        Button(onClick = reader::toggleAdjust) { Text("完成") }
    }
}
