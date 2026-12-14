package com.getaway.app.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class EngineTest {
    private val today = LocalDate.of(2026, 12, 14)
    private val group = listOf(Traveller("IN"), Traveller("IN"), Traveller("GB"), Traveller("SG"))
    private val base = TripRequest(LocalDate.of(2027, 3, 6), LocalDate.of(2027, 3, 11), 50000.0, Currency.INR, Basis.EACH, group, today = today)

    private fun names(r: TripRequest) = Engine(r).search().cards.map { it.name }

    @Test fun defaultGroupGetsThreeTrips() {
        val o = Engine(base).search()
        assertEquals(listOf("Da Nang", "Phuket", "Bali"), o.cards.map { it.name })
        assertTrue(o.cards[0].hi.contains("47,200"))
        assertEquals("e-Visa for 2 of 4 · apply by 21 Jan", o.cards[0].visaLabel)
    }

    @Test fun usdBudgetShowsDollars() {
        val o = Engine(base.copy(budget = 540.0, currency = Currency.USD)).search()
        assertEquals("$508", o.cards[0].hi)
    }

    @Test fun lateEvisaDropsVietnam() {
        val r = base.copy(depart = LocalDate.of(2027, 1, 10), ret = LocalDate.of(2027, 1, 14), budget = 65000.0)
        assertFalse("Da Nang" in names(r))
    }

    @Test fun unknownPassportShowsNothing() {
        val o = Engine(base.copy(travellers = group.dropLast(1) + Traveller("BR"))).search()
        assertTrue(o.cards.isEmpty())
        assertTrue(o.noneText.contains("Brazil"))
    }

    @Test fun reentryBlockStopsAllTrips() {
        val o = Engine(base.copy(travellers = listOf(Traveller("IN"), Traveller("GB", canReenter = false)))).search()
        assertTrue(o.cards.isEmpty())
    }

    @Test fun neverPadsToThree() {
        val o = Engine(base.copy(minRating = 4.5, minClass = 4)).search()
        assertEquals(2, o.cards.size)
    }

    @Test fun badDatesRejected() {
        assertFalse(checkDates(LocalDate.of(2027, 3, 6), LocalDate.of(2027, 3, 1), today).ok)
        assertFalse(checkDates(LocalDate.of(2026, 12, 10), LocalDate.of(2026, 12, 20), today).ok)
        assertFalse(checkDates(LocalDate.of(2027, 3, 1), LocalDate.of(2027, 3, 20), today).ok)
    }

    @Test fun indianGrouping() {
        assertEquals("₹1,23,45,678", Money(Currency.INR).fmt(12345678.0))
    }
}
