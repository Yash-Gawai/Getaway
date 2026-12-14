package com.getaway.app.data

/**
 * Sample data for the dummy app. Same numbers as the clickable prototype.
 * None of this is live: fares, hotels and visa rules are placeholders until the
 * app calls the backend (POST /v1/search).
 */

enum class VisaType(val rank: Int) { FREE(0), ARRIVAL(1), EVISA(2) }

enum class Scene { COAST, HILLS, TEMPLE, CITY }

enum class Season(val label: String) { PEAK("Peak season"), SHOULDER("Shoulder"), LOW("Low season") }

/** One passport's entry rule for one country. [fee] in INR. */
data class VisaRule(val type: VisaType, val fee: Int, val label: String, val note: String)

/** [total5Nights] is the price for one room for 5 nights, in INR. */
data class Hotel(val total5Nights: Int, val rating: Double, val reviews: Int, val stars: Int, val area: String)

data class Destination(
    val id: String,
    val name: String,
    val country: String,
    val countryCode: String,
    val season: Season,
    val fare: Int,
    val bagFee: Int,
    val flight: String,
    val seen: String,
    val route: String,
    val transfers: Int,
    val insurance: Int,
    /** Daily spend for 5 days, INR. */
    val daily5: Int,
    val hotels: List<Hotel>,
    val forexMax: Int,
    val reason: String,
    val weather: String,
    val days: List<String>,
    val scene: Scene,
)

data class SurpriseSet(val mood: String, val ids: List<String>)

object SampleData {
    /** Sample exchange rate. A real build reads a dated daily rate from the backend. */
    const val USD_INR = 92.86
    const val FX_AS_OF = "4 Dec 2026"

    private fun h(t: Int, r: Double, n: Int, s: Int, a: String) = Hotel(t, r, n, s, a)

    val destinations: Map<String, Destination> = listOf(
        Destination(
            "dad", "Da Nang", "Vietnam", "VN", Season.SHOULDER, 21400, 3200, "1 stop · 7h 40m", "seen 3 h ago",
            "Single ticket via a verified hub", 1200, 600, 10000,
            listOf(h(12000, 4.3, 820, 3, "An Thuong"), h(12800, 4.1, 410, 3, "My Khe beach"), h(13400, 4.0, 95, 3, "Han river"),
                h(15200, 4.5, 1500, 4, "My Khe beach"), h(16000, 4.6, 2100, 4, "Han river"), h(10500, 3.8, 600, 3, "City centre"),
                h(11000, 4.4, 38, 3, "An Thuong")),
            700, "Dry spring weather; e-visa fits with time to spare.", "25°C · light rain · start of the dry months",
            listOf("Land 11:40, evening by the river", "Day trip to Hoi An old town", "Beach morning, Son Tra peninsula later", "Free day; fly out early on the last day"),
            Scene.COAST,
        ),
        Destination(
            "hkt", "Phuket", "Thailand", "TH", Season.PEAK, 18900, 2800, "1 stop · 6h 05m", "seen 5 h ago",
            "Single ticket via Bangkok, domestic connection", 1500, 600, 12000,
            listOf(h(14000, 4.2, 700, 3, "Kata"), h(15000, 4.0, 260, 3, "Karon"), h(16500, 4.6, 1900, 4, "Kata"),
                h(17200, 4.5, 980, 4, "Patong"), h(18000, 4.3, 540, 4, "Kamala"), h(19000, 4.7, 2600, 5, "Kata Noi"),
                h(12000, 3.9, 1200, 3, "Patong")),
            800, "Peak dry season and no visa paperwork.", "32°C · dry · busy",
            listOf("Land, sunset at Kata beach", "Phi Phi islands boat day", "Old Phuket town and markets", "Beach morning, fly out on the last day"),
            Scene.COAST,
        ),
        Destination(
            "dps", "Bali", "Indonesia", "ID", Season.LOW, 26800, 0, "Direct · 5h 55m", "seen 2 h ago",
            "Direct flight; bag included in fare", 1400, 600, 10000,
            listOf(h(11000, 4.3, 640, 3, "Sanur"), h(12000, 4.1, 300, 3, "Seminyak"), h(13500, 4.4, 880, 4, "Sanur"),
                h(14200, 4.6, 1400, 4, "Ubud"), h(15600, 4.5, 720, 4, "Seminyak"), h(9000, 3.6, 900, 3, "Kuta"),
                h(16800, 4.8, 2100, 5, "Nusa Dua")),
            700, "Quiet beaches; expect afternoon showers.", "27°C · afternoon showers · quiet",
            listOf("Land, check in near Sanur beach", "Ubud rice terraces", "Uluwatu temple at sunset", "Slow morning, fly out on the last day"),
            Scene.TEMPLE,
        ),
        Destination(
            "pkr", "Pokhara", "Nepal", "NP", Season.PEAK, 17600, 2400, "1 stop · 5h 20m", "seen 4 h ago",
            "Single ticket via Kathmandu, domestic connection", 900, 600, 8000,
            listOf(h(8000, 4.2, 500, 3, "Lakeside"), h(8600, 4.0, 180, 3, "Lakeside"), h(9800, 4.5, 900, 4, "Lakeside"),
                h(11000, 4.6, 1300, 4, "Sedi Bagar"), h(12000, 4.4, 420, 4, "Lakeside"), h(6500, 3.7, 300, 2, "Damside")),
            500, "Clear spring views of the Annapurnas.", "20°C · dry · clear mornings",
            listOf("Land, lakeside evening", "Sunrise at Sarangkot", "Short hike to the Peace Pagoda", "Paragliding or rest, fly out on the last day"),
            Scene.HILLS,
        ),
        Destination(
            "dli", "Da Lat", "Vietnam", "VN", Season.SHOULDER, 23100, 3200, "1 stop · 9h 05m", "seen 3 h ago",
            "Single ticket via a verified hub", 1500, 600, 9000,
            listOf(h(9200, 4.2, 380, 3, "Centre"), h(9800, 4.0, 150, 3, "Xuan Huong lake"), h(11400, 4.5, 700, 4, "Centre"),
                h(12600, 4.4, 260, 4, "Centre"), h(14000, 4.6, 900, 4, "Tuyen Lam lake")),
            650, "Cool pine-hill town in its dry months.", "18°C · dry · cool nights",
            listOf("Land, night market", "Waterfalls and coffee farms", "Lake and flower gardens", "Slow morning, fly out on the last day"),
            Scene.HILLS,
        ),
        Destination(
            "bkk", "Bangkok", "Thailand", "TH", Season.PEAK, 14200, 2800, "Direct · 4h 00m", "seen 6 h ago",
            "Direct flight", 900, 600, 11000,
            listOf(h(10000, 4.1, 1400, 3, "Silom"), h(10800, 4.3, 900, 3, "Ari"), h(12400, 4.5, 2200, 4, "Sukhumvit"),
                h(13600, 4.4, 800, 4, "Riverside"), h(15600, 4.7, 3100, 5, "Riverside"), h(8000, 3.8, 700, 2, "Khao San")),
            750, "Shortest flight; street food at every corner.", "33°C · dry · hot afternoons",
            listOf("Land, Chinatown food walk", "Grand Palace and river boats", "Floating market day trip", "Markets, fly out on the last day"),
            Scene.CITY,
        ),
        Destination(
            "sgn", "Ho Chi Minh City", "Vietnam", "VN", Season.SHOULDER, 19800, 3200, "1 stop · 7h 10m", "seen 3 h ago",
            "Single ticket via a verified hub", 1000, 600, 9500,
            listOf(h(9000, 4.2, 800, 3, "District 1"), h(9600, 4.0, 240, 3, "District 3"), h(11200, 4.5, 1300, 4, "District 1"),
                h(12400, 4.3, 500, 4, "District 1"), h(14400, 4.6, 1900, 4, "District 1")),
            650, "Dry season and some of Asia's best street food.", "31°C · dry · humid",
            listOf("Land, Ben Thanh market", "Street-food tour by scooter", "Mekong Delta day trip", "Coffee and shopping, fly out on the last day"),
            Scene.CITY,
        ),
    ).associateBy { it.id }

    val searchIds = listOf("dad", "hkt", "dps")

    val surpriseSets = listOf(
        SurpriseSet("Mountains", listOf("pkr", "dli")),
        SurpriseSet("Food", listOf("bkk", "sgn", "dad")),
    )

    /**
     * Sample entry rules: destination country -> passport -> rule. Only India, UK and
     * Singapore passports have rules here; every other passport counts as unknown,
     * which the engine treats as "can't show this trip".
     * The e-visa label is built by the engine because it depends on the travel date.
     */
    val visaRules: Map<String, Map<String, VisaRule>> = mapOf(
        "VN" to mapOf(
            "IN" to VisaRule(VisaType.EVISA, 2100, "e-Visa", "We allow the embassy's upper figure of 30 working days plus 2 days' buffer."),
            "GB" to VisaRule(VisaType.FREE, 0, "Visa-free, up to 45 days", "Rule checked for your entry date."),
            "SG" to VisaRule(VisaType.FREE, 0, "Visa-free, up to 30 days", "Rule checked for your entry date."),
        ),
        "TH" to mapOf(
            "IN" to VisaRule(VisaType.FREE, 0, "Visa-free", "Bring a return ticket."),
            "GB" to VisaRule(VisaType.FREE, 0, "Visa-free", "Bring a return ticket."),
            "SG" to VisaRule(VisaType.FREE, 0, "Visa-free", "Bring a return ticket."),
        ),
        "ID" to mapOf(
            "IN" to VisaRule(VisaType.ARRIVAL, 2700, "Visa on arrival", "Pay at the airport or online before you fly."),
            "GB" to VisaRule(VisaType.ARRIVAL, 2700, "Visa on arrival", "Pay at the airport or online before you fly."),
            "SG" to VisaRule(VisaType.FREE, 0, "Visa-free, up to 30 days", "Rule checked for your entry date."),
        ),
        "NP" to mapOf(
            "IN" to VisaRule(VisaType.FREE, 0, "No visa needed", "Carry your passport or voter ID."),
            "GB" to VisaRule(VisaType.ARRIVAL, 2500, "Visa on arrival", "Pay on arrival at the airport."),
            "SG" to VisaRule(VisaType.ARRIVAL, 2500, "Visa on arrival", "Pay on arrival at the airport."),
        ),
    )
}
