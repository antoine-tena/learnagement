"""Coefficients saisis : d'une évaluation dans son module, d'un module dans une UE."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, NaiveDatetime

# Strictement positif, comme la base ; `None` retire le coefficient.
Coefficient = Annotated[Decimal, Field(gt=0, max_digits=5, decimal_places=2)]


class ModuleCoefficientUpdate(BaseModel):
    coefficient: Coefficient | None


class AssessmentCoefficientUpdate(BaseModel):
    """Une évaluation est désignée par son type et sa date, dans le module de l'adresse."""

    id_evaluation_type: int
    date: NaiveDatetime
    coefficient: Coefficient | None
