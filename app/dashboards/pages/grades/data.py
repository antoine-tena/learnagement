from dotenv import load_dotenv
import pandas as pd
import math

import app_tools

load_dotenv()

# Deux notes plus proches qu'un demi-centième sont les mêmes : une moyenne recalculée ici peut
# différer de celle de l'API au-delà.
GRADE_TIE_TOLERANCE = 0.005
# Le podium va jusqu'à ce rang.
PODIUM_RANK_COUNT = 3


def grade_band(grade: float) -> int:
    """La tranche [n, n + 1[ d'une note ; 20 a la sienne."""
    # L'arrondi efface l'erreur de calcul d'une moyenne : 12,999999999999998 est un 13.
    return math.floor(round(grade, 6))


def calcul_informations(notes_promo: pd.Series, note_eleve=None):
    if note_eleve is None:
        note_eleve = notes_promo.iloc[0]

    # 1 pour la meilleure note ; les ex æquo partagent leur rang.
    classement = 1 + int((notes_promo > note_eleve + GRADE_TIE_TOLERANCE).sum())

    moyenne = notes_promo.mean()
    mediane = notes_promo.median()
    ecart_type = notes_promo.std()

    X_notes = list(range(21))  # liste qui va de 0 à 20
    effectifs = notes_promo.map(grade_band).value_counts()
    Y_notes = [int(effectifs.get(tranche, 0)) for tranche in X_notes]

    bande_eleve = grade_band(note_eleve)
    couleur = [
        "#007bff" if i != bande_eleve else "#D10065" if i < 10 else "#65D100" for i in X_notes
    ]

    return classement, moyenne, mediane, ecart_type, X_notes, Y_notes, couleur


def grades_by_student(evaluations: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par numéro d'étudiant : son nom et la moyenne de ses notes.

    Deux homonymes restent deux ; un étudiant sans aucune note n'y figure pas.
    """
    graded = evaluations.dropna(subset=["evaluation"]).astype({"evaluation": float})
    return graded.groupby("id_etudiant").agg(
        etudiant=("etudiant", "first"), evaluation=("evaluation", "mean")
    )


def podium_lines(students: pd.DataFrame) -> list[str]:
    """Les étudiants des trois premiers rangs, du meilleur au moins bon ; les ex æquo
    partagent leur rang. `students` vient de `grades_by_student`."""
    homonyms = students["etudiant"].duplicated(keep=False)
    lines = []
    ranking = students.sort_values(["evaluation", "etudiant"], ascending=[False, True])
    for number, student in ranking.iterrows():
        grade = student["evaluation"]
        rank = 1 + int((students["evaluation"] > grade + GRADE_TIE_TOLERANCE).sum())
        if rank > PODIUM_RANK_COUNT:
            break
        name = student["etudiant"] + (f" (n° {number})" if homonyms[number] else "")
        lines.append(f"{rank}{'er' if rank == 1 else 'e'} : {name}, {grade:.2f}/20")
    return lines


def get_notes_eleves(token, id_etudiant):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/evaluations/classical/etudiants/{id_etudiant}"),
        token=token,
    )
    return df


def get_average_notes_promo(token, id_module):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(
            f"/evaluations/classical/modules/{id_module}/average/"
        ),
        token=token,
    )
    return df


def get_data_promo(token, id_module):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/evaluations/classical/modules/{id_module}/"),
        token=token,
    )
    return df


def get_modules_byIdEtudiant(token, id_etudiant):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/modules/etudiants/{id_etudiant}/"), token=token
    )
    return df


def get_data_prof(token, id_enseignant):
    df = app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(f"/evaluations/classical/enseignants/{id_enseignant}"),
        token=token,
    )
    return df


def get_student_averages(token, id_etudiant):
    """Moyennes par module et par UE, calculées par l'API."""
    return app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(
            f"/evaluations/classical/etudiants/{id_etudiant}/averages"
        ),
        token=token,
    )


def get_teacher_averages(token, id_enseignant):
    """Moyenne de chaque étudiant dans chaque module de l'enseignant."""
    return app_tools.get_endpoint(
        url=app_tools.get_python_backend_url(
            f"/evaluations/classical/enseignants/{id_enseignant}/averages"
        ),
        token=token,
    )
