"""Le rang et la moyenne d'une promo aux notes décimales."""

import pandas as pd
import pytest

from pages.grades.data import calcul_informations


@pytest.mark.parametrize(("grade", "lower_grades"), [(12.0, 0), (12.5, 1), (12.75, 2), (13.0, 3)])
def test_rank_compares_the_grades_to_the_hundredth(grade: float, lower_grades: int) -> None:
    promo = pd.Series([12.5, 13.0, 12.0, 12.75])

    rank, *_ = calcul_informations(promo, grade)

    assert rank == lower_grades


def test_rank_finds_an_average_the_api_rounded_to_six_decimals() -> None:
    promo = pd.Series([11.0, 12.666667, 14.0])
    own_average = pd.Series([12.0, 13.0, 13.0]).mean()

    rank, *_ = calcul_informations(promo, own_average)

    assert rank == 1


def test_average_of_12_5_and_13_is_12_75() -> None:
    _, average, median, *_ = calcul_informations(pd.Series([12.5, 13.0]), 12.5)

    assert (average, median) == (12.75, 12.75)
