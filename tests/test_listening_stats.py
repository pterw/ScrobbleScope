"""Listening statistics: every figure, its rule and its stated population."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from scrobblescope.listening_stats import (
    album_play_statistics,
    best_day,
    current_streak,
    daily_average,
    heatmap_statistics,
    utc_date,
)
from tests.helpers import kpi_window, load_kpi_cases

NEW_YORK = timezone(timedelta(hours=-5))
TOKYO = timezone(timedelta(hours=9))


def _window(first, days, plays=None):
    """A zero-filled window of *days* days from *first* with *plays* by ISO date."""
    counts = {(first + timedelta(days=n)).isoformat(): 0 for n in range(days)}
    counts.update(plays or {})
    return counts


class TestUtcDate:
    @pytest.mark.parametrize(
        ("moment", "expected"),
        [
            pytest.param(
                datetime(2026, 3, 1, 23, 30, tzinfo=NEW_YORK),
                date(2026, 3, 2),
                id="new_york_next_day",
            ),
            pytest.param(
                datetime(2026, 3, 2, 6, 0, tzinfo=TOKYO),
                date(2026, 3, 1),
                id="tokyo_previous_day",
            ),
        ],
    )
    def test_utc_date_converts_offset_to_utc_day(self, moment, expected):
        """
        GIVEN an aware datetime in a negative or positive UTC offset near midnight
        WHEN utc_date converts it to a calendar day
        THEN the returned date matches the UTC calendar day.
        """
        assert utc_date(moment) == expected

    def test_the_date_is_read_in_utc_whatever_the_host_zone_is(self):
        """A host in UTC hides a conversion that uses the system zone, so fake one.

        The moment is 20:00 UTC on 1 March. A host east of UTC (Tokyo here)
        would call it 2 March; the answer must be 1 March on every host.
        Mutation: ``moment.astimezone()`` with no argument returns 2 March.
        """

        class _MomentOnATokyoHost(datetime):
            def astimezone(self, tz=None):
                return super().astimezone(TOKYO if tz is None else tz)

        moment = _MomentOnATokyoHost(2026, 3, 1, 20, 0, tzinfo=UTC)
        assert utc_date(moment) == date(2026, 3, 1)

    def test_a_naive_moment_is_refused(self):
        """A naive datetime has no zone to convert from, so any answer is a guess."""
        with pytest.raises(ValueError, match="timezone"):
            utc_date(datetime(2026, 3, 1, 23, 30))


class TestCurrentStreak:
    def test_utc_midnight_decides_which_day_a_play_belongs_to(self):
        """A play at 23:30 in New York on 1 March is 2 March in UTC, so 2 March
        has a play and the streak is 3. Read in local time the play lands on
        1 March, 2 March is quiet, and the streak is 2."""
        counts = _window(date(2026, 2, 25), 6)
        for moment in (
            datetime(2026, 2, 28, 12, 0, tzinfo=UTC),
            datetime(2026, 3, 1, 12, 0, tzinfo=UTC),
            datetime(2026, 3, 1, 23, 30, tzinfo=NEW_YORK),
        ):
            counts[utc_date(moment).isoformat()] += 1
        assert current_streak(counts, date(2026, 3, 2)) == 3

    def test_an_empty_window_has_no_streak(self):
        assert current_streak({}, date(2026, 3, 10)) == 0


class TestBestDay:
    def test_a_tie_goes_to_the_earlier_day_whatever_order_the_days_arrive_in(self):
        """The later day comes first in the mapping; only sorting finds the earlier one."""
        counts = {"2026-03-09": 4, "2026-03-02": 4, "2026-03-05": 1}
        assert best_day(counts) == (date(2026, 3, 2), 4)

    def test_an_empty_mapping_has_no_best_day(self):
        assert best_day({}) == (None, 0)


class TestDailyAverage:
    def test_the_average_is_not_rounded(self):
        counts = _window(date(2026, 3, 1), 3, {"2026-03-01": 1})
        assert daily_average(counts) == pytest.approx(1 / 3)

    def test_an_empty_window_averages_zero_not_an_error(self):
        assert daily_average({}) == 0.0


@pytest.mark.parametrize("case", load_kpi_cases(), ids=lambda c: c["name"])
def test_the_published_figures_are_the_ones_the_pinned_kpis_show(case):
    """Same table the browser harness checks, so the Python rules agree with
    what readers saw before the move.

    Mutation: anchor the streak on the window's first day, or break ties
    toward the later day, and the matching cases fail.
    """
    _, to_iso, counts = kpi_window(case)
    stats = heatmap_statistics(counts, date.fromisoformat(to_iso))
    expected = case["expected"]
    best = stats["best_day"]["value"]
    # A window with no plays publishes a null best-day date: it has no best
    # day, and the page shows no date for it (the case's empty best_label).
    best_label = ""
    if best["date"] is not None:
        best_date = date.fromisoformat(best["date"])
        best_label = f"{best_date:%b}".upper() + f" {best_date.day}"

    assert f"{stats['total_plays']['value']:,}" == expected["scrobbles"]
    assert f"{stats['daily_average']['value']:.1f}" == expected["daily_average"]
    assert str(best["count"]) == expected["best_count"]
    assert best_label == expected["best_label"]
    assert str(stats["current_streak"]["value"]) == expected["streak"]
    assert set(stats) == {
        "total_plays",
        "daily_average",
        "best_day",
        "current_streak",
    }
    assert (
        len({fact["population"] for fact in stats.values() if fact["population"]}) == 4
    )


class TestAlbumPlayStatistics:
    @pytest.mark.parametrize(
        ("rows", "expected_listed", "expected_matched"),
        [
            pytest.param(
                [
                    {"play_count": 50},
                    {"play_count": 45, "unmatched_reason": "no_spotify_match"},
                    {"play_count": 40},
                    {"play_count": 35, "unmatched_reason": "provider_unavailable"},
                ],
                170,
                90,
                id="mixed_matched_and_unmatched",
            ),
            pytest.param(
                [{"play_count": 50}, {"play_count": 40}],
                90,
                90,
                id="matched_only",
            ),
            pytest.param([], 0, 0, id="empty_rows"),
            pytest.param(
                [{"play_count": None}, {}, {"play_count": 4}],
                4,
                4,
                id="missing_or_null_play_count",
            ),
        ],
    )
    def test_album_play_statistics_counts(
        self, rows, expected_listed, expected_matched
    ):
        """
        GIVEN album rows that are mixed, matched-only, empty, or missing play_count
        WHEN album_play_statistics aggregates plays_listed and plays_matched
        THEN plays_listed totals every row, plays_matched excludes unmatched rows, and both carry non-empty population descriptions.
        """
        stats = album_play_statistics(rows)
        assert set(stats) == {"plays_listed", "plays_matched"}
        assert stats["plays_listed"]["value"] == expected_listed
        assert stats["plays_matched"]["value"] == expected_matched
        assert (
            stats["plays_listed"]["population"] != stats["plays_matched"]["population"]
        )
        assert all(fact["population"] for fact in stats.values())
