"""Tables SQLAlchemy du groupe class_etu_ext."""

import sqlalchemy as sa


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "CLASS_absence",
        metadata,
        sa.Column("id_session", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_etudiant", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_absence_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_session"],
            ["CLASS_session.id_session"],
            name="FK_absence_as_session",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_session", "id_etudiant"),
        sa.Index("FK_absence_as_etudiant", "id_etudiant"),
        sa.Index("SECONDARY", "id_session", "id_etudiant", unique=True),
    )
    sa.Table(
        "CLASS_session",
        metadata,
        sa.Column("id_session", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("id_module_sequence", sa.Integer(), nullable=False),
        sa.Column("id_groupe", sa.Integer(), nullable=False),
        sa.Column("id_enseignant", sa.Integer()),
        sa.Column("schedule", sa.DateTime()),
        sa.ForeignKeyConstraint(
            ["id_groupe"],
            ["LNM_groupe.id_groupe"],
            name="FK_seance_to_be_affected_as_groupe",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module_sequence"],
            ["MAQUETTE_module_sequence.id_module_sequence"],
            name="FK_seance_to_be_affected_as_module_sequence",
            ondelete="CASCADE",
            onupdate="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_session_to_enseignant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_session"),
        sa.Index("FK_seance_to_be_affected_as_groupe", "id_groupe"),
        sa.Index("FK_session_to_enseignant", "id_enseignant"),
        sa.Index("SECONDARY", "id_module_sequence", "id_groupe", unique=True),
    )
    sa.Table(
        "ETU_classical_evaluation",
        metadata,
        sa.Column(
            "id_classical_evaluation",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.Column("id_evaluation_type", sa.Integer(), nullable=False),
        sa.Column("evaluation", sa.Integer(), nullable=False),
        sa.Column("date", sa.DateTime(), nullable=False),
        sa.Column("id_module", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_classical_evaluation_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_evaluation_type"],
            ["LNM_evaluation_type.id_evaluation_type"],
            name="FK_classical_evaluation_as_evaluation_type",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module"],
            ["MAQUETTE_module.id_module"],
            name="FK_classical_evaluation_as_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_classical_evaluation"),
        sa.Index("FK_classical_evaluation_as_module", "id_module"),
        sa.Index("FK_evaluation_type", "id_evaluation_type"),
        sa.Index("FK_id_etudiant", "id_etudiant"),
        sa.Index("SECONDARY", "id_etudiant", "evaluation", "date", "id_module", unique=True),
    )
    sa.Table(
        "ETU_competence_evaluation",
        metadata,
        sa.Column(
            "id_competence_evaluation",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.Column("id_apprentissage_critique", sa.Integer(), nullable=False),
        sa.Column("id_evaluation_type", sa.Integer(), nullable=False),
        sa.Column("evaluation", sa.String(15), nullable=False),
        sa.Column("date", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_apprentissage_critique"],
            ["APC_apprentissage_critique.id_apprentissage_critique"],
            name="FK_competence_evaluation_as_apprentissage_critique",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_competence_evaluation_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_evaluation_type"],
            ["LNM_evaluation_type.id_evaluation_type"],
            name="FK_competence_evaluation_as_evaluation_type",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_competence_evaluation"),
        sa.Index("FK_competence_evaluation_as_apprentissage_critique", "id_apprentissage_critique"),
        sa.Index("FK_competence_evaluation_as_evaluation_type", "id_evaluation_type"),
        sa.Index("SECONDARY", "id_etudiant", "id_apprentissage_critique", "date", unique=True),
    )
    sa.Table(
        "ETU_polypoint",
        metadata,
        sa.Column(
            "id_polypoint", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("intitule", sa.String(100), nullable=False),
        sa.Column("tache", sa.String(50), nullable=False),
        sa.Column("nb_point", sa.Integer(), nullable=False),
        sa.Column("annee_universitaire", sa.String(9), nullable=False),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_polypoint_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_polypoint"),
        sa.Index("FK_polypoint_as_etudiant", "id_etudiant"),
        sa.Index("SECONDARY", "intitule", "tache", "nb_point", "annee_universitaire", unique=True),
    )
    sa.Table(
        "EXT_seance_planned",
        metadata,
        sa.Column(
            "id_seance_planned", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("id_seance_type", sa.Integer(), nullable=False),
        sa.Column("date", sa.DateTime(), nullable=False),
        sa.Column("duree_h", sa.Time(), nullable=False),
        sa.Column("id_module", sa.Integer(), nullable=False),
        sa.Column("id_enseignant", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id_seance_planned"),
        sa.Index("SECONDARY", "date", "id_enseignant", "id_module", "id_seance_type", unique=True),
        comment="Data extracted from calendar system",
    )
