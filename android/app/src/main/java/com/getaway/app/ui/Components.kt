package com.getaway.app.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.getaway.app.data.Scene
import com.getaway.app.data.VisaType

/** Small uppercase teal label above titles. */
@Composable
fun Eyebrow(text: String, color: Color = G.c.teal) {
    Text(text.uppercase(), color = color, fontSize = 11.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 1.4.sp)
}

/** Serif title; the part in [em] is italic teal. */
@Composable
fun SerifTitle(before: String, em: String = "", after: String = "", size: Int = 34) {
    val teal = G.c.teal
    Text(
        buildAnnotatedString {
            append(before)
            if (em.isNotEmpty()) withStyle(SpanStyle(color = teal, fontStyle = FontStyle.Italic)) { append(em) }
            append(after)
        },
        fontFamily = Serif, fontSize = size.sp, lineHeight = (size * 1.1).sp, color = G.c.ink, letterSpacing = (-0.8).sp,
    )
}

@Composable
fun SoftCard(modifier: Modifier = Modifier, radius: Dp = 18.dp, bg: Color = G.c.surface, content: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(radius))
            .background(bg)
            .border(1.dp, G.c.line, RoundedCornerShape(radius))
            .padding(15.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
        content = content,
    )
}

@Composable
fun Pill(text: String, bg: Color, ink: Color) {
    Text(
        text,
        Modifier.clip(RoundedCornerShape(99.dp)).background(bg).padding(horizontal = 10.dp, vertical = 6.dp),
        color = ink, fontSize = 11.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1,
    )
}

@Composable
fun VisaPill(type: VisaType, label: String) {
    val c = G.c
    when (type) {
        VisaType.FREE -> Pill("✓ $label", c.mint, c.teal)
        VisaType.ARRIVAL -> Pill("◇ $label", c.blueSoft, c.blueInk)
        VisaType.EVISA -> Pill("◇ $label", c.amberSoft, c.amberInk)
    }
}

@Composable
fun SeasonPill(label: String) = Pill("☀ $label", G.c.cream, G.c.sub)

@Composable
fun Note(text: String, bg: Color = G.c.amberSoft, ink: Color = G.c.amberInk) {
    Text(
        text,
        Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(bg).padding(horizontal = 13.dp, vertical = 11.dp),
        color = ink, fontSize = 12.sp, lineHeight = 17.sp,
    )
}

@Composable
fun SectionHeading(title: String, aside: String? = null) {
    Row(Modifier.fillMaxWidth().padding(top = 18.dp, bottom = 2.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(title, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, color = G.c.ink, modifier = Modifier.weight(1f))
        if (aside != null) Text(aside, fontSize = 11.sp, color = G.c.muted)
    }
}

@Composable
fun BrandMark(size: Dp = 32.dp) {
    Box(
        Modifier.size(size).clip(RoundedCornerShape(topStart = 12.dp, topEnd = 12.dp, bottomEnd = 12.dp, bottomStart = 4.dp)).background(G.c.teal),
        contentAlignment = Alignment.Center,
    ) { Text("✈", color = G.c.onTeal, fontSize = (size.value * 0.5).sp) }
}

/** Small flat illustration for a destination, drawn in code. */
@Composable
fun SceneArt(scene: Scene, modifier: Modifier = Modifier) {
    Canvas(modifier.clip(RoundedCornerShape(16.dp))) {
        val w = size.width
        val h = size.height
        fun x(v: Float) = v / 90f * w
        fun y(v: Float) = v / 90f * h
        val sky = when (scene) {
            Scene.COAST -> Color(0xFFD8EFE6)
            Scene.TEMPLE -> Color(0xFFE9E5D9)
            Scene.CITY -> Color(0xFFD9E7E6)
            Scene.HILLS -> Color(0xFFE5EBDB)
        }
        drawRect(sky)
        drawCircle(Color(0xFFEFC38A), radius = x(13f), center = Offset(x(65f), y(25f)))
        when (scene) {
            Scene.COAST -> {
                drawPath(Path().apply { moveTo(0f, y(48f)); quadraticTo(x(20f), y(37f), x(45f), y(49f)); quadraticTo(x(70f), y(60f), w, y(48f)); lineTo(w, h); lineTo(0f, h); close() }, Color(0xFFA3D4CB))
                drawPath(Path().apply { moveTo(0f, y(59f)); quadraticTo(x(23f), y(43f), x(45f), y(59f)); quadraticTo(x(68f), y(75f), w, y(59f)); lineTo(w, h); lineTo(0f, h); close() }, Color(0xFF5BA89E))
                drawLine(Color(0xFFF5F5DF), Offset(x(17f), y(77f)), Offset(x(46f), y(56f)), strokeWidth = x(3f), cap = StrokeCap.Round)
            }
            Scene.HILLS -> {
                drawPath(Path().apply { moveTo(x(-20f), y(88f)); lineTo(x(25f), y(30f)); lineTo(x(51f), y(64f)); lineTo(x(69f), y(42f)); lineTo(x(112f), y(88f)); close() }, Color(0xFF9ABFA8))
                drawPath(Path().apply { moveTo(x(-20f), h); lineTo(x(26f), y(52f)); lineTo(x(55f), y(77f)); lineTo(x(70f), y(61f)); lineTo(x(105f), h); close() }, Color(0xFF528B7C))
                drawPath(Path().apply { moveTo(x(14f), y(44f)); lineTo(x(25f), y(30f)); lineTo(x(36f), y(44f)) }, Color(0xFFF8F8E8), style = Stroke(width = x(3f)))
            }
            Scene.TEMPLE -> {
                drawRect(Color(0xFF83A894), Offset(0f, y(81f)), Size(w, y(9f)))
                drawRect(Color(0xFF628F7F), Offset(x(20f), y(49f)), Size(x(52f), y(31f)))
                drawPath(Path().apply { moveTo(x(13f), y(50f)); lineTo(x(46f), y(26f)); lineTo(x(79f), y(50f)); close() }, Color(0xFFAF8766))
                drawRect(Color(0xFFE4E6D2), Offset(x(40f), y(61f)), Size(x(13f), y(19f)))
            }
            Scene.CITY -> {
                drawRect(Color(0xFF8AB8AC), Offset(x(14f), y(42f)), Size(x(20f), y(41f)))
                drawRect(Color(0xFF8AB8AC), Offset(x(32f), y(23f)), Size(x(22f), y(60f)))
                drawRect(Color(0xFF8AB8AC), Offset(x(56f), y(48f)), Size(x(23f), y(35f)))
                drawRect(Color(0xFF63988C), Offset(0f, y(82f)), Size(w, y(8f)))
                listOf(22f to 54f, 39f to 39f, 48f to 39f, 62f to 60f).forEach { (a, b) ->
                    drawLine(Color.White, Offset(x(a), y(b)), Offset(x(a), y(b + 7f)), strokeWidth = x(3f))
                }
            }
        }
    }
}
