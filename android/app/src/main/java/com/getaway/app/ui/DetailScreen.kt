package com.getaway.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
private fun CheckLine(icon: String, title: String, alert: Boolean = false, body: @Composable () -> Unit) {
    val c = G.c
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Box(
            Modifier.size(33.dp).clip(RoundedCornerShape(12.dp)).background(if (alert) c.amberSoft else c.mint),
            contentAlignment = Alignment.Center,
        ) { Text(icon, color = if (alert) c.amberInk else c.teal, fontSize = 15.sp) }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
            body()
        }
    }
}

@Composable
private fun Body(text: String) = Text(text, fontSize = 12.sp, lineHeight = 18.sp, color = G.c.sub)

@Composable
fun DetailScreen(vm: AppViewModel) {
    val d = vm.detail
    val c = G.c
    val uri = LocalUriHandler.current
    Scaffold(
        topBar = { BackBar("Trip details") { vm.back() } },
        containerColor = c.page,
        bottomBar = {
            if (d != null) Row(
                Modifier.fillMaxWidth().background(c.page).navigationBarsPadding().padding(horizontal = 20.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text("Est. range / person", fontSize = 10.sp, color = c.muted)
                    Text(d.eachRange.removeSuffix(" each"), fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                }
                Button(
                    onClick = { uri.openUri("https://www.google.com/travel/flights") },
                    shape = RoundedCornerShape(15.dp), modifier = Modifier.height(50.dp),
                ) { Text("Check fares ↗", fontWeight = FontWeight.ExtraBold) }
            }
        },
    ) { pad ->
        if (d == null) {
            Text("This trip no longer fits your settings.", Modifier.padding(pad).padding(20.dp), color = c.sub)
            return@Scaffold
        }
        LazyColumn(
            Modifier.fillMaxSize().padding(pad),
            contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item {
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp))
                        .background(Brush.linearGradient(listOf(c.mint, c.cream))).padding(20.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Eyebrow("✦ A trip worth exploring")
                        Text(d.name, fontFamily = Serif, fontSize = 34.sp, color = c.ink, lineHeight = 36.sp)
                        Text("${d.country} · ${d.nightsLabel}", fontSize = 12.sp, color = c.sub)
                    }
                    SceneArt(d.scene, Modifier.size(84.dp))
                }
            }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp), modifier = Modifier.padding(vertical = 4.dp)) {
                    VisaPill(d.visaType, d.visaLabel)
                    SeasonPill(d.seasonLabel)
                }
                Text(d.tripLine, fontSize = 12.sp, color = c.muted)
            }

            item { SectionHeading("Before you book", "Checks for every passport") }
            item {
                SoftCard {
                    CheckLine("⚑", "Entry rules", alert = d.visaType != com.getaway.app.data.VisaType.FREE) {
                        d.visaRows.forEach { v ->
                            Column(Modifier.padding(top = 4.dp)) {
                                Text("${v.who} · ${v.rule}", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = c.ink)
                                Body(v.note)
                            }
                        }
                        d.reentryNote?.let { Body(it) }
                    }
                }
            }
            item {
                SoftCard {
                    CheckLine("▣", d.passportLine) { Body("Most countries want 6 months of validity after you return. Check each passport.") }
                }
            }
            item {
                SoftCard {
                    CheckLine("↪", "Flight & transit") { Body("${d.flight}. ${d.route}.") }
                }
            }
            item {
                SoftCard {
                    CheckLine("☀", "Season outlook") { Body(d.weather) }
                }
            }

            item { SectionHeading("What it may cost", "Per person") }
            item {
                SoftCard {
                    d.rows.forEachIndexed { i, r ->
                        if (i > 0) HorizontalDivider(color = c.line)
                        Row(verticalAlignment = Alignment.Top) {
                            Column(Modifier.weight(1f)) {
                                Text(r.label, fontSize = 13.sp, color = c.ink)
                                Text(r.sub, fontSize = 11.sp, color = c.muted)
                            }
                            Text(r.value, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                        }
                    }
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(13.dp)).background(c.mint).padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text("Estimated range / person", fontSize = 10.sp, color = c.sub)
                            Text(d.eachRange.removeSuffix(" each"), fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                        }
                        Column(horizontalAlignment = Alignment.End) {
                            Text("Group", fontSize = 10.sp, color = c.sub)
                            Text(d.groupRange, fontSize = 12.sp, fontWeight = FontWeight.Bold, color = c.ink)
                        }
                    }
                    Text(
                        if (d.withinBudget) "Within budget even at the upper estimate." else "Over budget at the upper estimate.",
                        fontSize = 12.sp, fontWeight = FontWeight.Bold, color = if (d.withinBudget) c.good else c.rose,
                    )
                }
            }

            item { SectionHeading("Hotels that pass", "Per room, your nights") }
            item {
                SoftCard {
                    Body(d.hotelsNote)
                    d.hotels.forEach { h ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(h.name, fontSize = 13.sp, color = c.ink)
                                Text(h.meta, fontSize = 11.sp, color = c.muted)
                            }
                            Text(h.price, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                        }
                    }
                }
            }

            item { SectionHeading("A taste of the trip", "Just a sketch") }
            item {
                SoftCard {
                    d.days.forEachIndexed { i, s ->
                        if (i > 0) HorizontalDivider(color = c.line)
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                "D${i + 1}",
                                Modifier.clip(RoundedCornerShape(9.dp)).border(1.dp, c.line, RoundedCornerShape(9.dp)).padding(horizontal = 8.dp, vertical = 5.dp),
                                fontSize = 10.sp, fontWeight = FontWeight.ExtraBold, color = c.ink,
                            )
                            Text(s, fontSize = 12.sp, color = c.sub)
                        }
                    }
                }
            }
            item {
                SoftCard(bg = c.mint) {
                    Text("Why this trip?", fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, color = c.ink)
                    Body("${d.reason} Sample data: verify fares and entry rules on official sources before booking.")
                }
            }
        }
    }
}
