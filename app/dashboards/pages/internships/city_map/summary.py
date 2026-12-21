"""Des nombres de stages par ville et par promo aux marqueurs et au résumé de la carte."""

import dash_leaflet as dl
import pandas as pd
from dash import html

CITY_COLUMNS = ["country", "city", "latitude", "longitude"]
MARKER_MIN_PX = 8
MARKER_MAX_PX = 30
MARKER_PX_PER_INTERNSHIP = 2


def cohort_labels(locations: pd.DataFrame) -> pd.Series:
    """« IDU4 » ; une promo sans filière le dit."""
    return pd.Series(
        [
            f"{row.program}{int(row.year)}" if pd.notna(row.program) else "Sans filière"
            for row in locations.itertuples()
        ],
        index=locations.index,
        dtype=str,
    )


def group_by_city(locations: pd.DataFrame, cohort: str | None) -> pd.DataFrame:
    """Une ligne par ville, pour toutes les promos ou pour celle choisie."""
    if locations.empty:
        return pd.DataFrame(columns=[*CITY_COLUMNS, "internship_count"])
    if cohort:
        locations = locations[cohort_labels(locations) == cohort]
    grouped = locations.groupby(CITY_COLUMNS, dropna=False, as_index=False)
    return grouped["internship_count"].sum()


def city_label(city) -> str:
    return f"{city.city} ({city.country})"


def city_markers(cities: pd.DataFrame) -> list[dl.CircleMarker]:
    """Un disque au centre de chaque ville située, d'autant plus grand qu'elle a de stages."""
    located = cities.dropna(subset=["latitude", "longitude"])
    return [
        dl.CircleMarker(
            center=[float(city.latitude), float(city.longitude)],
            radius=min(
                MARKER_MIN_PX + MARKER_PX_PER_INTERNSHIP * int(city.internship_count),
                MARKER_MAX_PX,
            ),
            children=dl.Tooltip(f"{city_label(city)} : {city.internship_count} stage(s)"),
        )
        for city in located.itertuples()
    ]


def map_summary(cities: pd.DataFrame) -> list:
    """Les stages situés et ceux qui ne le sont pas, avec leurs villes."""
    unlocated = cities[cities["latitude"].isna() | cities["longitude"].isna()]
    unlocated_count = int(unlocated["internship_count"].sum())
    located_count = int(cities["internship_count"].sum()) - unlocated_count
    sentence = html.P(f"{located_count} stage(s) sur la carte, {unlocated_count} sans coordonnées.")
    if unlocated.empty:
        return [sentence]
    items = [
        html.Li(f"{city_label(city)} : {city.internship_count}") for city in unlocated.itertuples()
    ]
    return [sentence, html.Ul(items)]
