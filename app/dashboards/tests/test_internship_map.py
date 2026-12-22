"""La carte des stages : villes groupées, stages sans coordonnées comptés, personnel seulement."""

from collections.abc import Callable
from typing import NoReturn

import dash_leaflet as dl
import pandas as pd
import pytest
from requests import Response
from requests.exceptions import HTTPError

import app_tools
from main_app.registry import build_menu_items
from pages.internships.city_map import callbacks
from pages.internships.city_map.layout import map_layout
from tests.test_stages_administratif import _Collector

ANNECY = {"city": "Annecy", "country": "France", "latitude": 45.8992, "longitude": 6.1294}
UNKNOWN = {"city": "Faverges", "country": "France", "latitude": None, "longitude": None}
LOCATIONS = pd.DataFrame(
    [
        ANNECY | {"program": "IDU", "year": 4, "internship_count": 2},
        ANNECY | {"program": "SEA", "year": 5, "internship_count": 1},
        UNKNOWN | {"program": "IDU", "year": 4, "internship_count": 3},
    ]
)


@pytest.fixture(autouse=True)
def signed_in_as_staff(sign_in: Callable[..., None]) -> None:
    sign_in("administratif")


def show_map(monkeypatch: pytest.MonkeyPatch, locations: pd.DataFrame, cohort: str | None = None):
    monkeypatch.setattr(app_tools, "get_endpoint", lambda **_kw: locations)
    registered = _Collector()
    callbacks.register_callbacks(registered)
    return registered.by_name["show_internship_map"](True, cohort)


def test_the_map_groups_by_city_and_counts_the_unlocated_ones(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options, summary, markers = show_map(monkeypatch, LOCATIONS)

    assert options == ["IDU4", "SEA5"]
    assert [(m.center, m.children.children) for m in markers] == [
        ([45.8992, 6.1294], "Annecy (France) : 3 stage(s)")
    ]
    assert "3 stage(s) sur la carte, 3 sans coordonnées." in str(summary)
    assert "Faverges (France) : 3" in str(summary)


def test_a_cohort_narrows_the_map(monkeypatch: pytest.MonkeyPatch) -> None:
    _options, summary, markers = show_map(monkeypatch, LOCATIONS, "SEA5")

    assert [m.children.children for m in markers] == ["Annecy (France) : 1 stage(s)"]
    assert "1 stage(s) sur la carte, 0 sans coordonnées." in str(summary)


def test_no_internship_gives_an_empty_map(monkeypatch: pytest.MonkeyPatch) -> None:
    options, summary, markers = show_map(monkeypatch, pd.DataFrame())

    assert (options, markers) == ([], [])
    assert "0 stage(s) sur la carte, 0 sans coordonnées." in str(summary)


def test_a_refused_map_says_so_and_shows_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(**_kwargs: object) -> NoReturn:
        response = Response()
        response.status_code = 403
        raise HTTPError("403", response=response)

    monkeypatch.setattr(app_tools, "get_endpoint", refused)
    registered = _Collector()
    callbacks.register_callbacks(registered)

    options, summary, markers = registered.by_name["show_internship_map"](True, None)

    assert (options, markers) == ([], [])
    assert "Accès refusé" in str(summary)


def test_the_tiles_come_from_openstreetmap_and_say_so() -> None:
    [tiles] = [c for c in map_layout()._traverse() if isinstance(c, dl.TileLayer)]

    assert tiles.url == "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    assert "openstreetmap.org/copyright" in tiles.attribution


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_map_is_for_staff_and_teachers_only(environment: str) -> None:
    menus = build_menu_items(environment)
    roles = [role for role, entries in menus.items() if "app10_carte" in dict(entries).values()]

    assert roles == ["administratif", "enseignant"]
