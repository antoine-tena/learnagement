from fastapi import APIRouter

from user.LNM_etudiant import (
    students_list,
    student_academic,
    student_internships,
)
from user.LNM_etudiant.students_list import (
    get_etudiants,
    AbsencesFilters,
    get_etudiants_absences,
    get_etudiant,
    get_etudiant_absences,
)
from user.LNM_etudiant.student_academic import (
    get_etudiant_load,
    get_etudiant_edt,
    get_etudiant_pastedt,
)
from user.LNM_etudiant.student_internships import (
    get_etudiants_stages,
)

router = APIRouter()
router.include_router(students_list.router)
router.include_router(student_academic.router)
router.include_router(student_internships.router)
