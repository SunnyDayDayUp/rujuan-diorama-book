package com.rujuan.reader.content

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.hover.spatialHoverEffect

internal val ink = Color(0xff443829)
internal val berry = Color(0xff982f33)
internal val pineInk = Color(0xff24584a)
internal val blueInk = Color(0xff27578c)

@Composable
internal fun Ink(text: String, size: Int = 22, color: Color = ink, modifier: Modifier = Modifier) {
    Text(text, modifier = modifier, color = color,
        style = PicoTheme.typography.bodyMedium.copy(fontFamily = FontFamily.Serif,
            fontSize = size.sp, lineHeight = (size + 9).sp))
}

@Composable
internal fun LetterPaper(
    height: Int, modifier: Modifier = Modifier, postmark: String = "", content: @Composable BoxScope.() -> Unit
) {
    val corners = RoundedCornerShape(9.dp)
    Box(modifier.size(496.dp, height.dp)
        .background(Color(0xfffdf4df), corners).border(2.dp,Color(0xffc5a780),corners)
        .padding(12.dp).border(1.dp, Color(0xffc5a780),corners).padding(22.dp)) {
        if (postmark.isNotEmpty()) Row(Modifier.align(Alignment.TopEnd).padding(end = 2.dp), verticalAlignment = Alignment.CenterVertically) {
            Ink(postmark + "  ", 15, berry)
            Box(Modifier.size(38.dp).border(2.dp, berry, CircleShape),contentAlignment = Alignment.Center) {
                Ink("✦", 22, berry)
            }
        }
        content()
    }
}

@Composable
internal fun WishPaper(text: String, onClip: () -> Unit) {
    LetterPaper(420, Modifier.spatialHoverEffect().clickable(onClick = onClip)) {
        Ink("愿 望 信", 21, pineInk)
        Ink(text, 25, ink, Modifier.align(Alignment.CenterStart))
        // The writer's identity is only confirmed at the stool in the next chapter.
        Ink("☆", 23, blueInk, Modifier.align(Alignment.BottomEnd))
    }
}
