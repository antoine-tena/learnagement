"""Le rang, l'histogramme et la moyenne d'une promo aux notes décimales."""

import pandas as pd
import pytest

from pages.grades.data import calcul_informations


@pytest.mark.parametrize(("grade", "expected_rank"), [(16.0, 1), (12.5, 2), (8.0, 4)])
def test_the_best_grade_is_first_and_tied_grades_share_a_rank(
    grade: float, expected_rank: int
) -> None:
    promo = pd.Series([16.0, 12.5, 12.5, 8.0])

    rank, *_ = calcul_informations(promo, grade)

    assert rank == expected_rank


@pytest.mark.parametrize(("grade", "expected_rank"), [(13.0, 1), (12.75, 2), (12.5, 3), (12.0, 4)])
def test_rank_compares_the_grades_to_the_hundredth(grade: float, expected_rank: int) -> None:
    promo = pd.Series([12.5, 13.0, 12.0, 12.75])

    rank, *_ = calcul_informations(promo, grade)

    assert rank == expected_rank


def test_rank_finds_an_average_the_api_rounded_to_six_decimals() -> None:
    promo = pd.Series([11.0, 12.666667, 14.0])
    own_average = pd.Series([12.0, 13.0, 13.0]).mean()

    rank, *_ = calcul_informations(promo, own_average)

    assert rank == 2


def test_histogram_counts_the_students_of_each_grade_band() -> None:
    promo = pd.Series([16.0, 12.5, 12.5, 8.0])

    *_, bands, counts, _colors = calcul_informations(promo, 16.0)

    assert bands == list(range(21))
    assert {band: count for band, count in zip(bands, counts) if count} == {8: 1, 12: 2, 16: 1}
    assert sum(counts) == len(promo)


def test_histogram_keeps_the_bounds_and_the_rounding_of_averages() -> None:
    # 0 et 20 ont leur barre ; 12,996667 reste sous 13, 12,999999999999998 est un 13.
    promo = pd.Series([0.0, 12.996667, 12.999999999999998, 19.99, 20.0])

    *_, counts, _colors = calcul_informations(promo, 0.0)

    assert {band: count for band, count in enumerate(counts) if count} == {
        0: 1,
        12: 1,
        13: 1,
        19: 1,
        20: 1,
    }


def test_average_of_12_5_and_13_is_12_75() -> None:
    _, average, median, *_ = calcul_informations(pd.Series([12.5, 13.0]), 12.5)

    assert (average, median) == (12.75, 12.75)
