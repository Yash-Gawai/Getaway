package com.getaway.app.engine

import com.getaway.app.data.Destination
import com.getaway.app.data.Hotel
import com.getaway.app.data.Scene
import com.getaway.app.data.SampleData
import com.getaway.app.data.VisaType
import com.getaway.app.data.countryName
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import kotlin.math.ceil
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToLong

/**
 * The trip checks, run on sample data. Same rules as the backend and the prototype:
 * never show an uncertain trip as feasible, and never pad to three.
 */

const val MAX_GROUP = 5
const val ORIGIN_COUNTRY = "IN"

enum class Currency { INR, USD }
enum class Basis { EACH, TOTAL }

data class Traveller(val passport: String, val canReenter: Boolean = true)

data class TripRequest(
    val depart: LocalDate,
    val ret: LocalDate,
    val budget: Double,
    val currency: Currency,
    val basis: Basis,
    val travellers: List<Traveller>,
    val minRating: Double = 4.0,
    val minClass: Int = 0,
    val bag: Boolean = true,
    val surprise: Boolean = false,
    val surpriseIdx: Int = 0,
    val today: LocalDate = LocalDate.now(),
)

/** Amounts arrive in INR and are shown in the request currency. */
class Money(private val currency: Currency, private val rate: Double = SampleData.USD_INR) {
    private fun group(n: Long, indian: Boolean): String {
        val neg = n < 0
        val s = kotlin.math.abs(n).toString()
        val out = if (!indian || s.length <= 3) {
            s.reversed().chunked(3).joinToString(",").reversed()
        } else {
            val last3 = s.takeLast(3)
            val rest = s.dropLast(3)
            rest.reversed().chunked(2).joinToString(",").reversed() + "," + last3
        }
        return if (neg) "-$out" else out
    }

    /** Number only, converted, no symbol. */
    fun plain(inr: Double): String = if (currency == Currency.USD) group((inr / rate).roundToLong(), false) else group(inr.roundToLong(), true)

    /** Converted from INR, with symbol. */
    fun fmt(inr: Double): String = symbol + plain(inr)

    /** A value already in the request currency. */
    fun native(v: Double): String = symbol + group(v.roundToLong(), currency == Currency.INR)

    val symbol: String get() = if (currency == Currency.USD) "$" else "₹"
}

private val MON = listOf("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
fun dShort(d: LocalDate) = "${d.dayOfMonth} ${MON[d.monthValue - 1]}"
fun dLong(d: LocalDate) = "${dShort(d)} ${d.year}"

fun subtractWorkingDays(d: LocalDate, n: Int): LocalDate {
    var x = d
    var left = n
    while (left > 0) {
        x = x.minusDays(1)
        if (x.dayOfWeek != DayOfWeek.SATURDAY && x.dayOfWeek != DayOfWeek.SUNDAY) left -= 1
    }
    return x
}

/** Date checks on the request, before any search. */
data class DateCheck(val nights: Int, val ok: Boolean, val message: String) {
    val usableDays: Int get() = max(1, nights - 1)
}

fun checkDates(depart: LocalDate, ret: LocalDate, today: LocalDate): DateCheck {
    val nights = ChronoUnit.DAYS.between(depart, ret).toInt()
    return when {
        nights < 1 -> DateCheck(nights, false, "Return must be after departure")
        !depart.isAfter(today) -> DateCheck(nights, false, "Departure must be after today (${dLong(today)})")
        nights > 14 -> DateCheck(nights, false, "Keep trips to 14 nights or fewer")
        else -> DateCheck(nights, true, "$nights ${if (nights == 1) "night" else "nights"} · ~${max(1, nights - 1)} ${if (nights == 2) "day" else "days"} to explore")
    }
}

data class VisaRow(val who: String, val rule: String, val note: String)

sealed class GroupVisa {
    data class Unknown(val missing: List<String>, val late: Boolean) : GroupVisa()
    data class Known(val type: VisaType, val label: String, val minFee: Int, val maxFee: Int, val rows: List<VisaRow>) : GroupVisa()
}

enum class Status { WITHIN, CLOSE, OVER, ENTRY, HOTELS }

data class Checked(
    val dest: Destination,
    val visa: GroupVisa,
    val status: Status,
    val lo: Double = 0.0,
    val hi: Double = 0.0,
    val hotels: List<Hotel> = emptyList(),
    val hotelCount: Int = 0,
)

data class TripCard(
    val id: String,
    val name: String,
    val country: String,
    val lo: String,
    val hi: String,
    val tag: String,
    val close: Boolean,
    val visaType: VisaType,
    val visaLabel: String,
    val seasonLabel: String,
    val meta: String,
    val reason: String,
    val rank: String,
    val fare: String,
    val whyFits: String,
    val scene: Scene,
)

sealed class Fix {
    object EditTravellers : Fix()
    object LoosenHotels : Fix()
    data class SetBudgetEach(val amount: Double) : Fix()
}

data class Suggestion(val title: String, val sub: String, val fix: Fix)

data class CostRow(val label: String, val sub: String, val value: String)
data class HotelRow(val name: String, val meta: String, val price: String)

data class TripDetail(
    val id: String,
    val name: String,
    val country: String,
    val reason: String,
    val visaRows: List<VisaRow>,
    val reentryNote: String?,
    val route: String,
    val rows: List<CostRow>,
    val eachRange: String,
    val groupRange: String,
    val withinBudget: Boolean,
    val hotels: List<HotelRow>,
    val hotelsNote: String,
    val weather: String,
    val days: List<String>,
    val passportLine: String,
    val tripLine: String,
    val visaLabel: String,
    val visaType: VisaType,
    val seasonLabel: String,
    val flight: String,
    val fare: String,
    val scene: Scene,
    val nightsLabel: String,
)

data class SearchOutcome(
    val title: String,
    val summary: String,
    val cards: List<TripCard>,
    val note: String,
    val noneText: String,
    val suggestion: Suggestion?,
    val surpriseMood: String?,
    /** Internal results, for the detail screen. */
    val checked: List<Checked>,
)

class Engine(private val req: TripRequest) {
    private val people = req.travellers.size
    private val pax: LinkedHashMap<String, Int> = LinkedHashMap<String, Int>().also { m -> req.travellers.forEach { m[it.passport] = (m[it.passport] ?: 0) + 1 } }
    private val dates = checkDates(req.depart, req.ret, req.today)
    private val nights = if (dates.ok) dates.nights else 5
    private val applyBy = subtractWorkingDays(req.depart, 32)
    private val evisaLate = applyBy.isBefore(req.today)
    val money = Money(req.currency)
    private val rate = SampleData.USD_INR
    private val budgetInr = if (req.currency == Currency.USD) req.budget * rate else req.budget
    private val budgetEach = if (req.basis == Basis.EACH) budgetInr else budgetInr / people
    private val rooms = ceil(people / 2.0).toInt()
    private val blocked = req.travellers.filter { it.passport != ORIGIN_COUNTRY && !it.canReenter }.map { it.passport }.distinct()
    private val ratingLabel = String.format(java.util.Locale.US, "%.1f+", req.minRating)
    private val classLabel = if (req.minClass > 0) "${req.minClass}★+" else "any"

    private fun pl(n: Int, one: String, many: String) = if (n == 1) one else many

    val range: String = if (req.depart.month == req.ret.month && req.depart.year == req.ret.year)
        "${req.depart.dayOfMonth}–${dShort(req.ret)}" else "${dShort(req.depart)} – ${dShort(req.ret)}"

    val budgetLong: String = money.native(req.budget) + if (req.basis == Basis.EACH) " each" else " total"

    fun groupVisa(dest: Destination): GroupVisa {
        val rules = SampleData.visaRules[dest.countryCode].orEmpty()
        val keys = pax.keys.toList()
        val missing = keys.filter { it !in rules }
        if (missing.isNotEmpty()) return GroupVisa.Unknown(missing, late = false)
        val late = keys.filter { rules.getValue(it).type == VisaType.EVISA }
        if (evisaLate && late.isNotEmpty()) return GroupVisa.Unknown(late, late = true)
        val worst = keys.map { rules.getValue(it).type }.maxByOrNull { it.rank } ?: VisaType.FREE
        val n = keys.filter { rules.getValue(it).type == worst }.sumOf { pax.getValue(it) }
        val fees = keys.map { rules.getValue(it).fee }
        val label = if (worst == VisaType.FREE) {
            if (keys.size > 1) "Visa-free for all" else "Visa-free"
        } else {
            (if (worst == VisaType.EVISA) "e-Visa" else "On arrival") +
                (if (n == people) " for all" else " for $n of $people") +
                (if (worst == VisaType.EVISA) " · apply by ${dShort(applyBy)}" else "")
        }
        val rows = keys.map { k ->
            val r = rules.getValue(k)
            val ruleText = when (r.type) {
                VisaType.EVISA -> "e-Visa · apply by ${dLong(applyBy)}"
                VisaType.ARRIVAL -> if (r.fee > 0) "${r.label} · about ${money.fmt(r.fee.toDouble())}" else r.label
                VisaType.FREE -> if (r.label == "Visa-free") "Visa-free on ${dLong(req.depart)}" else r.label
            }
            VisaRow("${countryName(k)} × ${pax.getValue(k)}", ruleText, "Rule in force on ${dLong(req.depart)}. ${r.note}")
        }
        return GroupVisa.Known(worst, label, fees.minOrNull() ?: 0, fees.maxOrNull() ?: 0, rows)
    }

    private fun share(total5: Int): Double = ((total5.toDouble() * nights / 5 * rooms / people) / 100).roundToLong() * 100.0

    private fun qualifying(d: Destination): List<Hotel> =
        d.hotels.filter { it.rating >= req.minRating && it.reviews >= 50 && it.stars >= req.minClass }.sortedBy { it.total5Nights }

    private fun check(d: Destination): Checked {
        val v = groupVisa(d)
        if (v is GroupVisa.Unknown) return Checked(d, v, Status.ENTRY)
        v as GroupVisa.Known
        val q = qualifying(d)
        if (q.size < 3) return Checked(d, v, Status.HOTELS, hotelCount = q.size)
        val base = d.fare + (if (req.bag) d.bagFee else 0) + d.transfers + d.insurance + d.daily5.toDouble() / 5 * nights
        val lo = base + v.minFee + share(q.first().total5Nights)
        val hi = base + v.maxFee + share(q[min(4, q.size - 1)].total5Nights) + d.forexMax
        val st = when {
            hi <= budgetEach -> Status.WITHIN
            (lo + hi) / 2 <= budgetEach -> Status.CLOSE
            else -> Status.OVER
        }
        return Checked(d, v, st, lo, hi, q, q.size)
    }

    private fun whyFits(c: Checked): String {
        if (c.status == Status.CLOSE) return "Fits only at the middle estimate. Check real prices before deciding."
        val room = budgetEach - c.hi
        return if (room < 1500) "Fits, but close to your limit at the upper estimate."
        else "Leaves about ${money.fmt(room)} per person even at the upper estimate."
    }

    fun search(): SearchOutcome {
        val set = SampleData.surpriseSets[req.surpriseIdx % SampleData.surpriseSets.size]
        val ids = if (req.surprise) set.ids else SampleData.searchIds
        val all = ids.map { check(SampleData.destinations.getValue(it)) }
        val within = all.filter { it.status == Status.WITHIN }
        val close = all.filter { it.status == Status.CLOSE }
        val shown = if (within.size >= 3) within.take(3) else (within + close).take(3)

        val cards = if (blocked.isNotEmpty()) emptyList() else shown.mapIndexed { i, c ->
            val v = c.visa as GroupVisa.Known
            TripCard(
                c.dest.id, c.dest.name, c.dest.country, money.fmt(c.lo), money.fmt(c.hi),
                if (c.status == Status.CLOSE) "Close to budget" else "Pick ${i + 1}", c.status == Status.CLOSE,
                v.type, v.label, c.dest.season.label,
                "$nights ${pl(nights, "night", "nights")} · ${c.dest.flight} · fare ${c.dest.seen}", c.dest.reason,
                if (i == 0 && c.status == Status.WITHIN) "✦ Best fit" else "Option 0${i + 1}",
                money.fmt(c.dest.fare.toDouble()), whyFits(c), c.dest.scene,
            )
        }

        val entryNotes = all.filter { it.status == Status.ENTRY }.map {
            val u = it.visa as GroupVisa.Unknown
            val who = u.missing.joinToString(" and ") { k -> countryName(k) }
            if (u.late) "${it.dest.name} left out: the e-visa for $who passports can take up to 30 working days, too late for ${dShort(req.depart)}."
            else "${it.dest.name} left out: no verified entry rule yet for $who passports."
        }
        val hotelNotes = all.filter { it.status == Status.HOTELS }.map {
            val n = it.hotelCount
            "${it.dest.name} left out: only $n ${pl(n, "hotel", "hotels")} rated $ratingLabel" +
                (if (req.minClass > 0) ", $classLabel class" else "") + " with 50+ reviews ${pl(n, "is", "are")} free on these dates."
        }
        val overN = all.count { it.status == Status.OVER || (it.status == Status.CLOSE && within.size >= 3) }
        val closeShown = shown.any { it.status == Status.CLOSE }
        val note = (entryNotes + hotelNotes +
            (if (closeShown) listOf("\"Close to budget\" trips fit only at the middle estimate.") else emptyList()) +
            (if (overN > 0 && shown.size < 3) listOf("$overN more went over budget at the upper estimate.") else emptyList())
            ).joinToString(" ")

        val priced = all.filter { it.hi > 0 }
        val strict = req.minRating > 4.0 || req.minClass > 0
        val minHi = priced.minOfOrNull { it.hi } ?: 0.0
        val suggestB = if (req.currency == Currency.USD) ceil(minHi / rate / 10) * 10 else ceil(minHi / 1000) * 1000
        val suggestInr = if (req.currency == Currency.USD) suggestB * rate else suggestB
        val fitAt = priced.count { it.hi <= suggestInr }
        val entryOnly = priced.isEmpty() && all.all { it.status == Status.ENTRY }
        val missingP = all.filter { it.status == Status.ENTRY && !(it.visa as GroupVisa.Unknown).late }
            .flatMap { (it.visa as GroupVisa.Unknown).missing }.distinct().joinToString(" and ") { countryName(it) }
        val allLate = all.filter { it.status == Status.ENTRY }.all { (it.visa as GroupVisa.Unknown).late }
        val hotelOut = all.any { it.status == Status.HOTELS }
        val useHotelFix = strict && (hotelOut || priced.isEmpty())

        val noneText = when {
            blocked.isNotEmpty() -> blocked.joinToString(" and ") { countryName(it) } +
                " passport holders may not be able to re-enter India after the trip, so no trip from Hyderabad works for the whole group. A multiple-entry Indian visa or OCI card fixes this."
            entryOnly && allLate -> "Every destination here needs an e-visa that can't be issued in time for ${dLong(req.depart)}. Try dates further out."
            entryOnly -> "No destination has a verified entry rule for $missingP passports yet, so we can't show a trip the whole group can take. These pairs go to the top of our verification queue."
            useHotelFix -> "With hotels rated $ratingLabel" + (if (req.minClass > 0) " and $classLabel class" else "") +
                ", no destination has 3 qualifying hotels free on these dates within budget."
            else -> "At $budgetLong, every trip goes over budget once the bag, hotel and local costs are added. We won't show trips you can't afford."
        }
        val suggestion = when {
            entryOnly || blocked.isNotEmpty() -> Suggestion("Edit who's going",
                if (blocked.isNotEmpty()) "Change the travellers or confirm re-entry" else "Change who's going", Fix.EditTravellers)
            useHotelFix -> Suggestion("Hotels 4.0+, any class", "Loosen the hotel filters; budget stays the same", Fix.LoosenHotels)
            priced.isNotEmpty() -> Suggestion("Budget ${money.native(suggestB)} each",
                "$fitAt ${pl(fitAt, "trip fits", "trips fit")} at that budget", Fix.SetBudgetEach(suggestB))
            else -> null
        }

        val title = when {
            req.surprise -> "Surprise trips"
            within.size >= 3 -> "3 trips you can take"
            else -> "${cards.size} ${pl(cards.size, "trip", "trips")} to consider"
        }
        val summary = "$range · $nights ${pl(nights, "night", "nights")} · $people ${pl(people, "person", "people")} · $budgetLong"
        return SearchOutcome(title, summary, cards, if (req.surprise) "" else note, noneText, suggestion,
            if (req.surprise) set.mood else null, all)
    }

    fun detail(c: Checked): TripDetail {
        val d = c.dest
        val v = c.visa as GroupVisa.Known
        val q = c.hotels
        val top = q[min(4, q.size - 1)]
        val rows = listOf(
            CostRow("Return flight", "Cached fare, ${d.seen}", money.fmt(d.fare.toDouble())),
            CostRow("Checked bag, 15 kg",
                if (!req.bag) "Not added" else if (d.bagFee > 0) "Estimate for this airline" else "Included in fare",
                if (req.bag) money.fmt(d.bagFee.toDouble()) else money.fmt(0.0)),
            CostRow("Hotel share, $nights ${pl(nights, "night", "nights")}",
                "$rooms ${pl(rooms, "room", "rooms")}, 2 per room",
                "${money.fmt(share(q.first().total5Nights))}–${money.plain(share(top.total5Nights))}"),
            CostRow("Daily spend", "$nights ${pl(nights, "day", "days")} · your setting", money.fmt(d.daily5.toDouble() / 5 * nights)),
            CostRow("Visa fee",
                if (v.maxFee == 0) "None" else if (v.minFee == v.maxFee) "Official fee" else "Depends on passport",
                if (v.minFee == v.maxFee) money.fmt(v.maxFee.toDouble()) else "${money.fmt(v.minFee.toDouble())}–${money.plain(v.maxFee.toDouble())}"),
            CostRow("Airport transfers", "Estimate", money.fmt(d.transfers.toDouble())),
            CostRow("Travel insurance", "Optional · estimate", money.fmt(d.insurance.toDouble())),
            CostRow("Card forex markup", "${money.fmt(0.0)} with a zero-markup card", "${money.fmt(0.0)}–${money.plain(d.forexMax.toDouble())}"),
        )
        val foreign = pax.keys.filter { it != ORIGIN_COUNTRY }
        val hotelRows = q.take(5).mapIndexed { i, h ->
            HotelRow("Hotel ${"ABCDE"[i]} · ${h.area}",
                String.format(java.util.Locale.US, "%.1f", h.rating) + " ★ · ${h.reviews} reviews · ${h.stars}★ class",
                money.fmt(h.total5Nights.toDouble() * nights / 5))
        }
        val ppUntil = req.ret.plusMonths(6)
        return TripDetail(
            d.id, d.name, d.country, d.reason, v.rows,
            if (foreign.isEmpty()) null else foreign.joinToString(", ") { countryName(it) } +
                " passport holders said they can re-enter India (multiple-entry visa or OCI).",
            d.route, rows,
            "${money.fmt(c.lo)}–${money.plain(c.hi)} each",
            "${money.fmt(c.lo * people)}–${money.plain(c.hi * people)} for $people",
            c.hi <= budgetEach, hotelRows,
            "${q.size} hotels pass your filters ($ratingLabel" + (if (req.minClass > 0) ", $classLabel" else "") + ", 50+ reviews) and are free on these dates",
            d.weather,
            d.days.take(max(1, min(d.days.size, dates.usableDays + 1))),
            "Passports valid until at least ${dLong(ppUntil)}",
            "${dLong(req.depart)} – ${dLong(req.ret)} · $nights nights · $people ${pl(people, "person", "people")}",
            v.label, v.type, d.season.label, d.flight, money.fmt(d.fare.toDouble()), d.scene,
            "$nights ${pl(nights, "night", "nights")}",
        )
    }
}
