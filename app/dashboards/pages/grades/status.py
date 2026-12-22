"""Ce que les pages de notes écrivent en toutes lettres : états et pondération."""

GRADED_STATUS = "graded"

STATUS_LABELS = {
    GRADED_STATUS: "Noté",
    "excused_absence": "Absent justifié",
    "unexcused_absence": "Absent non justifié",
    "exempted": "Dispensé",
}

UNWEIGHTED_LABEL = "moyenne non pondérée"


def status_label(assessment_status: str) -> str:
    return STATUS_LABELS.get(assessment_status, assessment_status)


def weighting_label(is_weighted: bool) -> str:
    return "moyenne pondérée" if is_weighted else UNWEIGHTED_LABEL
