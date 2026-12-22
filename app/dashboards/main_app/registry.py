"""Registre des applications Dash, icônes et menus par rôle."""

icon_map = {
    "app2": "fa-solid fa-chart-pie",
    "app3": "fa-solid fa-user-minus",
    "app4": "fa-solid fa-user-graduate",
    "app5": "fa-solid fa-chalkboard-teacher",
    "app7": "fa-solid fa-briefcase",
    "app8": "fa-solid fa-book",
    "app9": "fa-solid fa-tasks",
    "app10": "fa-solid fa-percentage",
    "apc_ens_dashboard": "fa-solid fa-graduation-cap",
    "connected": "fa-solid fa-check",
    "disconnected": "fa-solid fa-xmark",
    "apc20_hub": "fa-solid fa-graduation-cap",
    "dashboard": "fa-solid fa-terminal",
    "exit": "fa-solid fa-arrow-right-from-bracket",
}


def import_apps():
    """Importe les layouts et callbacks de toutes les applications Dash."""
    from apc_dash.apc_hub import apc_hub_layout, register_apc_hub_callbacks
    from pages.competencies.student import (
        student_layout as competencies_student_layout,
        register_callbacks as register_competencies_student,
    )
    from pages.attendance.staff import (
        staff_layout as attendance_staff_layout,
        register_callbacks as register_attendance_staff,
    )
    from pages.attendance.teacher import (
        teacher_layout as attendance_teacher_layout,
        register_callbacks as register_attendance_teacher,
    )
    from pages.attendance.student import (
        student_layout as attendance_student_layout,
        register_callbacks as register_attendance_student,
    )
    from pages.grades.student import (
        student_layout as grades_student_layout,
        register_callbacks as register_grades_student,
    )
    from pages.grades.teacher import (
        teacher_layout as grades_teacher_layout,
        register_callbacks as register_grades_teacher,
    )
    from pages.curriculum.modules_teacher_edit import (
        teacher_edit_layout as modules_teacher_edit_layout,
        register_callbacks_edit as register_modules_teacher_edit,
    )
    from pages.curriculum.modules_teacher_view import (
        teacher_view_layout as modules_teacher_view_layout,
        register_callbacks_view as register_modules_teacher_view,
    )
    from pages.teaching_load.staff import (
        staff_layout as teaching_load_staff_layout,
        register_callbacks as register_teaching_load_staff,
    )
    from pages.teaching_load.teacher import (
        teacher_layout as teaching_load_teacher_layout,
        register_callbacks as register_teaching_load_teacher,
    )
    from pages.teaching_load.student import (
        student_layout as teaching_load_student_layout,
        register_callbacks as register_teaching_load_student,
    )
    from pages.deliverables.student import (
        student_layout as deliverables_student_layout,
        register_callbacks as register_deliverables_student,
    )
    from pages.internships.staff import (
        staff_layout as internships_staff_layout,
        register_callbacks as register_internships_staff,
    )
    from pages.internships.city_map import (
        map_layout as internships_map_layout,
        register_callbacks as register_internships_map,
    )
    from pages.internships.teacher import (
        teacher_layout as internships_teacher_layout,
        register_callbacks as register_internships_teacher,
    )
    from pages.internships.student import (
        student_layout as internships_student_layout,
        register_callbacks as register_internships_student,
    )
    from pages.curriculum.dependencies import (
        dependencies_layout,
        register_callbacks as register_dependencies,
    )
    from pages.dependances_new import (
        app11_new_layout,
        register_callbacks as register_callbacks_app11_new,
    )
    from pages.curriculum.assessment_rules import (
        assessment_rules_layout,
        register_callbacks as register_assessment_rules,
    )
    from pages.checks_administratif import (
        app14_administratif_layout,
        register_callbacks as register_callbacks_app14_administratif,
    )

    from pages.people.staff import (
        staff_layout as people_staff_layout,
        register_callbacks as register_people_staff,
    )
    from pages.curriculum.staff import (
        staff_layout as curriculum_staff_layout,
        register_callbacks as register_curriculum_staff,
    )

    return {
        "app2": (competencies_student_layout, register_competencies_student),
        "app3_administratif": (attendance_staff_layout, register_attendance_staff),
        "app3_enseignant": (attendance_teacher_layout, register_attendance_teacher),
        "app3_etudiant": (attendance_student_layout, register_attendance_student),
        "app4_enseignant": (grades_teacher_layout, register_grades_teacher),
        "app4_etudiant": (grades_student_layout, register_grades_student),
        "app5_enseignant_view": (
            modules_teacher_view_layout,
            register_modules_teacher_view,
        ),
        "app5_enseignant_edit": (
            modules_teacher_edit_layout,
            register_modules_teacher_edit,
        ),
        "app7_administratif": (teaching_load_staff_layout, register_teaching_load_staff),
        "app7_enseignant": (teaching_load_teacher_layout, register_teaching_load_teacher),
        "app7_etudiant": (teaching_load_student_layout, register_teaching_load_student),
        "app9": (deliverables_student_layout, register_deliverables_student),
        "app10_administratif": (internships_staff_layout, register_internships_staff),
        "app10_enseignant": (internships_teacher_layout, register_internships_teacher),
        "app10_etudiant": (internships_student_layout, register_internships_student),
        "app10_carte": (internships_map_layout, register_internships_map),
        "app11": (dependencies_layout, register_dependencies),
        "app11_new": (app11_new_layout, register_callbacks_app11_new),
        "app13_administratif": (assessment_rules_layout, register_assessment_rules),
        "app14_administratif": (app14_administratif_layout, register_callbacks_app14_administratif),
        "app15_administratif": (people_staff_layout, register_people_staff),
        "app16_administratif": (curriculum_staff_layout, register_curriculum_staff),
        "apc20_hub": (apc_hub_layout, register_apc_hub_callbacks),
    }


def build_menu_items(environment: str | None) -> dict[str, list[tuple[str, str]]]:
    """Construit le menu latéral par rôle selon l'environnement."""
    menu_items: dict[str, list[tuple[str, str]]] = {
        "administratif": [
            ("Absences", "app3_administratif"),
            ("Gestion des stages", "app10_administratif"),
            ("Carte des stages", "app10_carte"),
            ("MCCC", "app13_administratif"),
            ("Check", "app14_administratif"),
            ("Charge enseignant", "app7_administratif"),
            ("Gestion des étudiants", "app15_administratif"),
            ("Maquette vs fichier", "app16_administratif"),
            ("Approche par compétences", "apc20_hub"),
        ],
        "enseignant": [
            ("Vue modules", "app5_enseignant_view"),
            ("MaJ modules", "app5_enseignant_edit"),
            ("Dépendance Séances", "app11"),
            ("MaJ Dépendance Séances", "app11_new"),
            ("Absences", "app3_enseignant"),
            ("Notes", "app4_enseignant"),
            ("Charge de travail", "app7_enseignant"),
            ("Tutorat stages", "app10_enseignant"),
            ("Carte des stages", "app10_carte"),
            # responsables de filière : le backend filtre ce que la page montre
            ("Maquette vs fichier", "app16_administratif"),
            ("Approche par compétences", "apc20_hub"),
        ],
        "etudiant": [
            ("Stages", "app10_etudiant"),
        ],
    }

    if environment == "dev":
        menu_items["etudiant"] += [
            ("Compétences", "app2"),
            ("Absences", "app3_etudiant"),
            ("Notes", "app4_etudiant"),
            ("Dépendance Séances", "app11"),
            ("Charge de travail", "app7_etudiant"),
            ("Avancement rendus", "app9"),
            ("Approche par compétences", "apc20_hub"),
        ]

    return menu_items
