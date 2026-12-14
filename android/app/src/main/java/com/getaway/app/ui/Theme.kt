package com.getaway.app.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily

/** Palette from the premium redesign: warm canvas, deep teal, mint and cream. */
data class Palette(
    val page: Color,
    val surface: Color,
    val ink: Color,
    val sub: Color,
    val muted: Color,
    val line: Color,
    val teal: Color,
    val onTeal: Color,
    val mint: Color,
    val cream: Color,
    val amberSoft: Color,
    val amberInk: Color,
    val roseSoft: Color,
    val rose: Color,
    val blueSoft: Color,
    val blueInk: Color,
    val good: Color,
)

val LightPalette = Palette(
    page = Color(0xFFF9F8F4), surface = Color.White, ink = Color(0xFF20352E), sub = Color(0xFF4A6157),
    muted = Color(0xFF5D7468), line = Color(0xFFE3E8E0), teal = Color(0xFF0A6358), onTeal = Color.White,
    mint = Color(0xFFE6F3EC), cream = Color(0xFFF3EDE1), amberSoft = Color(0xFFFFF2DD), amberInk = Color(0xFF8A5019),
    roseSoft = Color(0xFFFFEDE7), rose = Color(0xFFA34D39), blueSoft = Color(0xFFDCEBFA), blueInk = Color(0xFF1E3A8A),
    good = Color(0xFF14532D),
)

val DarkPalette = Palette(
    page = Color(0xFF11231E), surface = Color(0xFF1B3029), ink = Color(0xFFEDF8EF), sub = Color(0xFFB7CBC1),
    muted = Color(0xFF9CB5AA), line = Color(0xFF335047), teal = Color(0xFF8DE1BC), onTeal = Color(0xFF0B2A24),
    mint = Color(0xFF24483D), cream = Color(0xFF304036), amberSoft = Color(0xFF453C2A), amberInk = Color(0xFFF6C68F),
    roseSoft = Color(0xFF4B302E), rose = Color(0xFFFFAC95), blueSoft = Color(0xFF263A55), blueInk = Color(0xFFBFD7F5),
    good = Color(0xFF8DE1BC),
)

val LocalPalette = staticCompositionLocalOf { LightPalette }

/** Shorthand: G.c.teal */
object G {
    val c: Palette
        @Composable @ReadOnlyComposable get() = LocalPalette.current
}

val Serif: FontFamily = FontFamily.Serif

@Composable
fun GetawayTheme(content: @Composable () -> Unit) {
    val dark = isSystemInDarkTheme()
    val p = if (dark) DarkPalette else LightPalette
    val scheme = if (dark) darkColorScheme(
        primary = p.teal, onPrimary = p.onTeal, background = p.page, surface = p.page, onBackground = p.ink,
        onSurface = p.ink, surfaceVariant = p.surface, onSurfaceVariant = p.sub, outline = p.line, outlineVariant = p.line,
        secondaryContainer = p.mint, onSecondaryContainer = p.teal, error = p.rose,
        surfaceContainerHigh = p.surface, surfaceContainerHighest = p.surface,
    ) else lightColorScheme(
        primary = p.teal, onPrimary = p.onTeal, background = p.page, surface = p.page, onBackground = p.ink,
        onSurface = p.ink, surfaceVariant = p.surface, onSurfaceVariant = p.sub, outline = Color(0xFFCFD8CF), outlineVariant = p.line,
        secondaryContainer = p.mint, onSecondaryContainer = p.teal, error = p.rose,
        surfaceContainerHigh = p.surface, surfaceContainerHighest = p.surface,
    )
    CompositionLocalProvider(LocalPalette provides p) {
        MaterialTheme(colorScheme = scheme, content = content)
    }
}
