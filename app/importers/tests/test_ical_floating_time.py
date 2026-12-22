"""Une heure sans fuseau est une heure du campus, pas une heure UTC (learnagement#T-110)."""

import pytest

from learnagement_scraping.ical_parser import parse_ics_datetime


@pytest.mark.parametrize(
    ("value", "utc"),
    [
        # Heure d'été puis heure d'hiver : le changement a lieu le 25 octobre 2026.
        ("20261024T080000", "2026-10-24T06:00:00+00:00"),
        ("20261026T080000", "2026-10-26T07:00:00+00:00"),
        ("20261026T080000Z", "2026-10-26T08:00:00+00:00"),
    ],
)
def test_time_without_zone_is_read_in_paris(value: str, utc: str) -> None:
    assert parse_ics_datetime(value).isoformat() == utc
