@file:OptIn(ExperimentalMaterial3Api::class)

package com.getaway.app.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.getaway.app.engine.Fix
import com.getaway.app.engine.TripCard
import kotlinx.coroutines.delay

@Composable
fun ThinkingScreen(vm: AppViewModel) {
    LaunchedEffect(Unit) {
        delay(1200)
        vm.screen = Screen.RESULTS
    }
    val c = G.c
    val spin by rememberInfiniteTransition(label = "orbit").animateFloat(
        0f, 360f, infiniteRepeatable(tween(5000, easing = LinearEasing), RepeatMode.Restart), label = "spin",
    )
    Box(Modifier.fillMaxSize().background(c.page), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp), modifier = Modifier.padding(32.dp)) {
            Box(
                Modifier.size(84.dp).rotate(spin).clip(CircleShape).border(2.dp, c.mint, CircleShape),
                contentAlignment = Alignment.Center,
            ) { Text("✧", fontSize = 32.sp, color = c.teal) }
            Eyebrow("Finding your next possibility")
            Text("Good things are taking shape.", fontFamily = Serif, fontSize = 28.sp, color = c.ink, textAlign = TextAlign.Center)
            Text("Checking entry rules for every passport, then season, fares and hotels.", fontSize = 13.sp, color = c.sub, textAlign = TextAlign.Center)
        }
    }
}

@Composable
fun BackBar(title: String, onBack: () -> Unit) {
    TopAppBar(
        title = { Text(title, fontSize = 14.sp, fontWeight = FontWeight.Bold, color = G.c.muted) },
        navigationIcon = {
            IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back", tint = G.c.ink) }
        },
        colors = TopAppBarDefaults.topAppBarColors(containerColor = G.c.page),
    )
}

@Composable
fun ResultsScreen(vm: AppViewModel) {
    val o = vm.outcome
    val c = G.c
    Scaffold(topBar = { BackBar("Your escapes") { vm.back() } }, containerColor = c.page) { pad ->
        LazyColumn(
            Modifier.fillMaxSize().padding(pad),
            contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 32.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (o.surpriseMood != null) item {
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(23.dp)).background(c.teal).padding(19.dp),
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Text("✦ Your surprise vibe", color = c.onTeal, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Text(o.surpriseMood, fontFamily = Serif, fontSize = 28.sp, color = c.onTeal)
                    Text("A little unpredictability, with every hard check still in place.", color = c.onTeal, fontSize = 12.sp)
                }
            }
            item {
                Row(verticalAlignment = Alignment.Top) {
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Eyebrow("Made for your time off")
                        SerifTitle(if (o.cards.isEmpty()) "No matches yet" else o.title, size = 30)
                    }
                    TextButton(onClick = { vm.screen = Screen.HOME }) { Text("Edit trip", fontWeight = FontWeight.ExtraBold) }
                }
                Spacer(Modifier.height(6.dp))
                Text("Hyderabad · ${o.summary}", fontSize = 12.sp, color = c.sub)
            }
            item { Note("Sample data. Fares, hotels and visa rules are placeholders until the app is connected to live checks.") }

            if (o.cards.isEmpty()) {
                item {
                    SoftCard(radius = 24.dp) {
                        Text("Not quite the right fit.", fontFamily = Serif, fontSize = 24.sp, color = c.ink)
                        Text(o.noneText, fontSize = 13.sp, lineHeight = 20.sp, color = c.sub)
                    }
                }
                item { SectionHeading("Try one small change") }
                o.suggestion?.let { s -> item { Suggestion(s.title, s.sub) { vm.apply(s.fix) } } }
                if (o.suggestion?.fix is Fix.SetBudgetEach && vm.bag) item {
                    Suggestion("Try without a checked bag", "A lighter estimate, same budget") { vm.bag = false }
                }
                item { Suggestion("Change who's going or the dates", "Back to your trip details") { vm.screen = Screen.HOME } }
            } else {
                items(o.cards, key = { it.id }) { card -> TripCardView(card, featured = card.rank.startsWith("✦")) { vm.open(card.id) } }
                if (o.note.isNotEmpty()) item {
                    SoftCard(bg = c.cream) {
                        Text("Why fewer than 3", fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                        Text(o.note, fontSize = 12.sp, lineHeight = 18.sp, color = c.sub)
                    }
                }
            }
            if (vm.surprise) item {
                OutlinedButton(onClick = { vm.reroll() }, modifier = Modifier.fillMaxWidth().height(48.dp), shape = RoundedCornerShape(14.dp)) {
                    Text("✦ Another surprise", fontWeight = FontWeight.ExtraBold, color = c.ink)
                }
            }
            item {
                Text(
                    "Per person: fare, bag, hotel share (2 per room), transfers, insurance, visa fee, daily spend and card forex. Verify fares and entry rules on official sources before booking.",
                    fontSize = 11.sp, lineHeight = 16.sp, color = c.muted,
                )
            }
        }
    }
}

@Composable
private fun Suggestion(title: String, sub: String, onClick: () -> Unit) {
    val c = G.c
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(13.dp)).background(c.surface).border(1.dp, c.line, RoundedCornerShape(13.dp))
            .clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
            Text(sub, fontSize = 11.sp, color = c.muted)
        }
        Text("↗", color = c.teal, fontSize = 16.sp)
    }
}

@Composable
private fun TripCardView(t: TripCard, featured: Boolean, onClick: () -> Unit) {
    val c = G.c
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(if (featured) c.mint.copy(alpha = 0.45f) else c.surface)
            .border(1.dp, if (featured) c.teal.copy(alpha = 0.35f) else c.line, RoundedCornerShape(22.dp))
            .clickable(onClick = onClick).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.Top) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    t.rank.uppercase(), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.8.sp,
                    color = if (t.close) c.amberInk else c.teal,
                )
                Text(t.name, fontFamily = Serif, fontSize = 26.sp, color = c.ink, lineHeight = 28.sp)
                Text(t.country, fontSize = 12.sp, color = c.muted)
            }
            SceneArt(t.scene, Modifier.size(76.dp))
        }
        HorizontalDivider(color = c.line)
        Row(verticalAlignment = Alignment.Bottom) {
            Column(Modifier.weight(1f)) {
                Text("Est. total / person", fontSize = 10.sp, color = c.muted)
                Text("${t.lo}–${t.hi}", fontSize = 21.sp, fontWeight = FontWeight.ExtraBold, color = c.ink, letterSpacing = (-0.6).sp)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text(t.fare, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                Text("Return fare", fontSize = 10.sp, color = c.muted)
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            VisaPill(t.visaType, t.visaLabel)
            SeasonPill(t.seasonLabel)
        }
        Text(t.meta, fontSize = 11.sp, color = c.sub)
        HorizontalDivider(color = c.line)
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(t.whyFits, fontSize = 12.sp, lineHeight = 17.sp, color = c.sub, modifier = Modifier.weight(1f))
            Box(Modifier.size(28.dp).clip(CircleShape).background(c.mint), contentAlignment = Alignment.Center) {
                Text("↗", color = c.teal, fontSize = 15.sp)
            }
        }
    }
}
