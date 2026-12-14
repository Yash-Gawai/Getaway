@file:OptIn(ExperimentalMaterial3Api::class)

package com.getaway.app.ui

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.getaway.app.data.COUNTRIES
import com.getaway.app.data.countryName
import com.getaway.app.engine.Basis
import com.getaway.app.engine.Currency
import com.getaway.app.engine.MAX_GROUP
import com.getaway.app.engine.ORIGIN_COUNTRY
import com.getaway.app.engine.dLong
import java.time.LocalDate
import java.time.temporal.ChronoUnit

@Composable
private fun FieldLabel(text: String) {
    Text(text, fontSize = 12.sp, fontWeight = FontWeight.Bold, color = G.c.sub)
}

@Composable
fun HomeScreen(vm: AppViewModel) {
    var picking by remember { mutableStateOf<String?>(null) }
    var passportFor by remember { mutableStateOf<Int?>(null) }
    val c = G.c

    Scaffold(
        containerColor = c.page,
        bottomBar = {
            Row(
                Modifier.fillMaxWidth().background(c.page).navigationBarsPadding().padding(horizontal = 20.dp, vertical = 12.dp),
                horizontalArrangement = Arrangement.spacedBy(9.dp),
            ) {
                Button(
                    onClick = { vm.search(false) }, enabled = vm.canSearch,
                    modifier = Modifier.weight(1.6f).height(52.dp), shape = RoundedCornerShape(15.dp),
                ) { Text(if (vm.canSearch) "Find my trips  →" else vm.findLabel, fontWeight = FontWeight.ExtraBold, maxLines = 1) }
                OutlinedButton(
                    onClick = { vm.search(true) }, enabled = vm.canSearch,
                    modifier = Modifier.weight(1f).height(52.dp), shape = RoundedCornerShape(15.dp),
                ) { Text("✦ Surprise", fontWeight = FontWeight.ExtraBold, color = c.ink, maxLines = 1) }
            }
        },
    ) { pad ->
        Column(
            Modifier.fillMaxSize().padding(pad).statusBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                BrandMark()
                Text("getaway", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = c.ink, letterSpacing = (-1).sp)
                Spacer(Modifier.weight(1f))
                Pill("SAMPLE DATA", c.cream, c.sub)
            }
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Eyebrow("Your next escape starts here ✦")
                SerifTitle("Where can we ", "actually", " go?")
                Text("Trips your whole group can take, inside budget, with entry rules that fit your dates.", fontSize = 14.sp, lineHeight = 21.sp, color = c.sub)
            }

            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(c.cream).padding(horizontal = 14.dp, vertical = 11.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text("✈ Flying from Hyderabad (HYD)", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = c.ink)
                    Text("Everyone departs together", fontSize = 11.sp, color = c.sub)
                }
            }

            // Dates
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                DateTile("Leaving on", vm.depart, Modifier.weight(1f)) { picking = "depart" }
                DateTile("Returning on", vm.ret, Modifier.weight(1f)) { picking = "return" }
            }
            val dc = vm.dateCheck
            Text(dc.message, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = if (dc.ok) c.sub else c.rose)

            // Budget
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                FieldLabel("Your budget")
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = vm.budgetText,
                        onValueChange = { v -> vm.budgetText = v.filter { it.isDigit() }.take(9) },
                        modifier = Modifier.weight(1f), singleLine = true, shape = RoundedCornerShape(13.dp),
                        prefix = { Text(if (vm.currency == Currency.USD) "$" else "₹") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    )
                    SingleChoiceSegmentedButtonRow(Modifier.width(132.dp)) {
                        Currency.values().forEachIndexed { i, cur ->
                            SegmentedButton(selected = vm.currency == cur, onClick = { vm.chooseCurrency(cur) }, shape = SegmentedButtonDefaults.itemShape(i, 2)) {
                                Text(cur.name, fontSize = 12.sp)
                            }
                        }
                    }
                }
                SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                    listOf(Basis.EACH to "Per person", Basis.TOTAL to "Total for group").forEachIndexed { i, (b, label) ->
                        SegmentedButton(selected = vm.basis == b, onClick = { vm.chooseBasis(b) }, shape = SegmentedButtonDefaults.itemShape(i, 2)) {
                            Text(label, fontSize = 12.sp)
                        }
                    }
                }
                Text(vm.fxLine, fontSize = 11.sp, color = c.muted)
            }

            // Travellers
            SoftCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Who's going", fontWeight = FontWeight.ExtraBold, fontSize = 14.sp, color = c.ink, modifier = Modifier.weight(1f))
                    Text("${vm.travellers.size} of $MAX_GROUP", fontSize = 12.sp, color = c.muted)
                }
                Text("Each person picks their own passport. Entry rules are checked for everyone.", fontSize = 12.sp, color = c.sub)
                vm.travellers.forEachIndexed { i, t ->
                    if (i > 0) HorizontalDivider(color = c.line)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("${i + 1}", fontSize = 12.sp, fontWeight = FontWeight.ExtraBold, color = c.muted, modifier = Modifier.width(20.dp))
                        Row(
                            Modifier.weight(1f).clip(RoundedCornerShape(12.dp)).background(c.cream).clickable { passportFor = i }
                                .padding(horizontal = 12.dp, vertical = 11.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text("${countryName(t.passport)} passport", fontSize = 14.sp, fontWeight = FontWeight.Bold, color = c.ink, maxLines = 1, modifier = Modifier.weight(1f))
                            Text("▾", color = c.muted)
                        }
                        IconButton(onClick = { vm.remove(i) }, enabled = vm.travellers.size > 1) {
                            Icon(Icons.Filled.Close, contentDescription = "Remove traveller ${i + 1}", tint = if (vm.travellers.size > 1) c.sub else c.line)
                        }
                    }
                    if (t.passport != ORIGIN_COUNTRY) {
                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(start = 20.dp)) {
                            Text(
                                if (t.canReenter) "Can re-enter India after the trip" else "Can't re-enter India yet · trips blocked",
                                fontSize = 12.sp, color = if (t.canReenter) c.sub else c.rose, modifier = Modifier.weight(1f),
                            )
                            Switch(checked = t.canReenter, onCheckedChange = { vm.toggleReentry(i) })
                        }
                    }
                }
                if (vm.travellers.size < MAX_GROUP) {
                    TextButton(onClick = { vm.add() }) {
                        Icon(Icons.Filled.Add, contentDescription = null)
                        Spacer(Modifier.width(6.dp))
                        Text("Add traveller", fontWeight = FontWeight.Bold)
                    }
                }
            }

            // Preferences, tucked away
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(c.surface).border(1.dp, c.line, RoundedCornerShape(14.dp))
                    .clickable { vm.prefsOpen = !vm.prefsOpen }.padding(horizontal = 14.dp, vertical = 13.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text("✧ Travel preferences", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = c.ink)
                    Text(vm.prefsSummary, fontSize = 11.sp, color = c.muted)
                }
                Text(if (vm.prefsOpen) "▴" else "▾", color = c.sub)
            }
            AnimatedVisibility(vm.prefsOpen) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(horizontal = 4.dp)) {
                    FieldLabel("Hotel rating")
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(4.0, 4.5).forEach { r -> Choice("$r+", vm.minRating == r) { vm.minRating = r } }
                    }
                    FieldLabel("Hotel class")
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(0, 3, 4).forEach { k -> Choice(if (k == 0) "Any" else "$k★+", vm.minClass == k) { vm.minClass = k } }
                    }
                    Text("Hotels only for now. They need 50+ reviews, and at least 3 must be free on your dates.", fontSize = 11.sp, color = c.muted)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("Include a checked bag", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = c.ink)
                            Text("15 kg, priced per airline", fontSize = 11.sp, color = c.muted)
                        }
                        Switch(checked = vm.bag, onCheckedChange = { vm.bag = it })
                    }
                }
            }
            Text("We bring back up to 3 trips, never padded. If we can't verify something, the trip stays out.", fontSize = 11.sp, color = c.muted, lineHeight = 16.sp)
            Spacer(Modifier.height(4.dp))
        }
    }

    picking?.let { which ->
        DatePick(if (which == "depart") vm.depart else vm.ret, onDismiss = { picking = null }) { d ->
            if (which == "depart") {
                val len = ChronoUnit.DAYS.between(vm.depart, vm.ret)
                vm.depart = d
                if (!vm.ret.isAfter(d)) vm.ret = d.plusDays(if (len in 1..14) len else 5)
            } else vm.ret = d
            picking = null
        }
    }
    passportFor?.let { i ->
        CountryPicker(onDismiss = { passportFor = null }) { code -> vm.setPassport(i, code); passportFor = null }
    }
}

@Composable
private fun Choice(label: String, on: Boolean, onClick: () -> Unit) {
    val c = G.c
    FilterChip(
        selected = on, onClick = onClick, label = { Text(label, fontWeight = FontWeight.Bold) }, shape = RoundedCornerShape(99.dp),
        colors = FilterChipDefaults.filterChipColors(selectedContainerColor = c.teal, selectedLabelColor = c.onTeal, containerColor = c.surface, labelColor = c.sub),
    )
}

@Composable
private fun DateTile(label: String, date: LocalDate, modifier: Modifier, onClick: () -> Unit) {
    val c = G.c
    Column(modifier, verticalArrangement = Arrangement.spacedBy(7.dp)) {
        FieldLabel(label)
        Text(
            dLong(date),
            Modifier.fillMaxWidth().clip(RoundedCornerShape(13.dp)).background(c.surface).border(1.dp, c.line, RoundedCornerShape(13.dp))
                .clickable(onClick = onClick).padding(horizontal = 12.dp, vertical = 14.dp),
            fontSize = 15.sp, fontWeight = FontWeight.Bold, color = c.ink,
        )
    }
}

private const val DAY_MS = 86_400_000L

@Composable
private fun DatePick(initial: LocalDate, onDismiss: () -> Unit, onPick: (LocalDate) -> Unit) {
    val state = rememberDatePickerState(initialSelectedDateMillis = initial.toEpochDay() * DAY_MS)
    DatePickerDialog(
        onDismissRequest = onDismiss,
        confirmButton = {
            TextButton(onClick = {
                val ms = state.selectedDateMillis
                if (ms != null) onPick(LocalDate.ofEpochDay(ms / DAY_MS)) else onDismiss()
            }) { Text("OK") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    ) { DatePicker(state = state) }
}

@Composable
private fun CountryPicker(onDismiss: () -> Unit, onPick: (String) -> Unit) {
    var query by remember { mutableStateOf("") }
    val c = G.c
    Dialog(onDismissRequest = onDismiss) {
        Surface(shape = RoundedCornerShape(24.dp), color = c.page) {
            Column(Modifier.padding(20.dp).heightIn(max = 580.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Eyebrow("Whose passport?")
                Text("Pick a country", fontFamily = Serif, fontSize = 24.sp, color = c.ink)
                OutlinedTextField(
                    value = query, onValueChange = { query = it }, singleLine = true, shape = RoundedCornerShape(13.dp),
                    modifier = Modifier.fillMaxWidth(), placeholder = { Text("Search 197 countries") },
                )
                val q = query.trim()
                val items = COUNTRIES.entries.filter { q.isEmpty() || it.value.contains(q, ignoreCase = true) || it.key.equals(q, ignoreCase = true) }
                LazyColumn(Modifier.fillMaxWidth()) {
                    items(items, key = { it.key }) { e ->
                        Text(
                            e.value,
                            Modifier.fillMaxWidth().clickable { onPick(e.key) }.padding(vertical = 13.dp, horizontal = 4.dp),
                            fontSize = 16.sp, color = c.ink,
                        )
                    }
                }
            }
        }
    }
}
