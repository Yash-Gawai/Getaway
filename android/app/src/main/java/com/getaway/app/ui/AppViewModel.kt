package com.getaway.app.ui

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import com.getaway.app.data.SampleData
import com.getaway.app.engine.Basis
import com.getaway.app.engine.Currency
import com.getaway.app.engine.Engine
import com.getaway.app.engine.Fix
import com.getaway.app.engine.MAX_GROUP
import com.getaway.app.engine.SearchOutcome
import com.getaway.app.engine.Traveller
import com.getaway.app.engine.TripDetail
import com.getaway.app.engine.TripRequest
import com.getaway.app.engine.checkDates
import java.time.LocalDate
import kotlin.math.roundToLong

enum class Screen { HOME, THINKING, RESULTS, DETAIL }

class AppViewModel : ViewModel() {
    private val today: LocalDate = LocalDate.now()

    var screen by mutableStateOf(Screen.HOME)
    var travellers by mutableStateOf(listOf(Traveller("IN"), Traveller("IN"), Traveller("GB"), Traveller("SG")))
    /** Default: about 11 weeks out, so an e-visa fits. */
    var depart by mutableStateOf(today.plusDays(80))
    var ret by mutableStateOf(today.plusDays(85))
    var budgetText by mutableStateOf("50000")
    var currency by mutableStateOf(Currency.INR)
    var basis by mutableStateOf(Basis.EACH)
    var minRating by mutableStateOf(4.0)
    var minClass by mutableStateOf(0)
    var bag by mutableStateOf(true)
    var surprise by mutableStateOf(false)
    var surpriseIdx by mutableStateOf(0)
    var selectedId by mutableStateOf<String?>(null)
    var prefsOpen by mutableStateOf(false)

    val prefsSummary: String get() = "Hotels ${minRating}+" + (if (minClass > 0) ", $minClass★+" else "") +
        " · " + (if (bag) "15 kg bag" else "No bag")

    val budget: Double get() = budgetText.toDoubleOrNull()?.takeIf { it > 0 } ?: 0.0
    val dateCheck get() = checkDates(depart, ret, today)
    val canSearch: Boolean get() = dateCheck.ok && budget > 0
    val findLabel: String get() = when {
        !dateCheck.ok -> "Fix the dates to search"
        budget <= 0 -> "Add a budget"
        else -> "Find trips"
    }
    val fxLine: String get() = "Prices shown in ${currency.name} · $1 = ₹${SampleData.USD_INR} (sample rate, ${SampleData.FX_AS_OF})"

    private fun request() = TripRequest(depart, ret, budget, currency, basis, travellers, minRating, minClass, bag, surprise, surpriseIdx, today)

    val outcome: SearchOutcome get() = Engine(request()).search()

    val detail: TripDetail? get() {
        val e = Engine(request())
        val o = e.search()
        val c = o.checked.firstOrNull { it.dest.id == selectedId && it.hi > 0 } ?: return null
        return e.detail(c)
    }

    fun setPassport(i: Int, code: String) { travellers = travellers.toMutableList().also { it[i] = Traveller(code, true) } }
    fun toggleReentry(i: Int) { travellers = travellers.toMutableList().also { it[i] = it[i].copy(canReenter = !it[i].canReenter) } }
    fun remove(i: Int) { if (travellers.size > 1) travellers = travellers.filterIndexed { j, _ -> j != i } }
    fun add() { if (travellers.size < MAX_GROUP) travellers = travellers + Traveller("IN") }

    fun chooseCurrency(c: Currency) {
        if (c == currency) return
        val b = budget
        budgetText = when (c) {
            Currency.USD -> ((b / SampleData.USD_INR / 10).roundToLong() * 10).toString()
            Currency.INR -> ((b * SampleData.USD_INR / 1000).roundToLong() * 1000).toString()
        }
        currency = c
    }

    fun chooseBasis(b: Basis) {
        if (b == basis) return
        val step = if (currency == Currency.USD) 10 else 1000
        val n = travellers.size
        budgetText = when (b) {
            Basis.TOTAL -> (budget * n).roundToLong().toString()
            Basis.EACH -> ((budget / n / step).roundToLong() * step).toString()
        }
        basis = b
    }

    fun search(surpriseMode: Boolean) {
        if (!canSearch) return
        surprise = surpriseMode
        screen = Screen.THINKING
    }

    fun reroll() { surpriseIdx += 1 }

    fun open(id: String) { selectedId = id; screen = Screen.DETAIL }

    fun apply(fix: Fix) {
        when (fix) {
            Fix.EditTravellers -> screen = Screen.HOME
            Fix.LoosenHotels -> { minRating = 4.0; minClass = 0 }
            is Fix.SetBudgetEach -> { basis = Basis.EACH; budgetText = fix.amount.roundToLong().toString() }
        }
    }

    fun back() {
        screen = when (screen) {
            Screen.DETAIL -> Screen.RESULTS
            else -> Screen.HOME
        }
    }
}
