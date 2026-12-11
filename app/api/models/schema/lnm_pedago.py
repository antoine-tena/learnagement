"""Tables SQLAlchemy du groupe lnm_pedago."""

import sqlalchemy as sa


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "LNM_rendu_module",
        metadata,
        sa.Column(
            "id_rendu_module", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("description", sa.String(100), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("id_module", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_module"],
            ["MAQUETTE_module.id_module"],
            name="FK_rendu_module_as_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_rendu_module"),
        sa.Index("FK_rendu_module_as_module", "id_module"),
        sa.Index("SECONDARY", "description", "date", "id_module", unique=True),
    )
    sa.Table(
        "LNM_rendu_module_as_enseignant",
        metadata,
        sa.Column("id_rendu_module", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_enseignant", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_rendu_module_as_enseignant_as_enseignant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_rendu_module"],
            ["LNM_rendu_module.id_rendu_module"],
            name="FK_rendu_module_as_enseignant_as_rendu_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_rendu_module", "id_enseignant"),
        sa.Index("FK_rendu_module_as_enseignant_as_enseignant", "id_enseignant"),
        sa.Index("SECONDARY", "id_rendu_module", "id_enseignant", unique=True),
    )
    sa.Table(
        "LNM_rendu_module_as_etudiant",
        metadata,
        sa.Column("id_rendu_module", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_etudiant", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("date_depot", sa.Date(), nullable=False),
        sa.Column("avancement", sa.Numeric(3, 2), nullable=False, server_default=sa.text("'0.00'")),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_rendu_module_as_etudiant_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_rendu_module"],
            ["LNM_rendu_module.id_rendu_module"],
            name="FK_rendu_module_as_etudiant_as_rendu_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_rendu_module", "id_etudiant"),
        sa.Index("FK_rendu_module_as_etudiant_as_etudiant", "id_etudiant"),
        sa.Index("SECONDARY", "id_rendu_module", "id_etudiant", unique=True),
    )
    sa.Table(
        "LNM_stage",
        metadata,
        sa.Column("id_stage", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("entreprise", sa.String(100), nullable=False),
        sa.Column("intitulé", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "adresse",
            sa.String(190),
            comment="5x38 caractères selon norme postale Afnor RNVP",
        ),
        sa.Column(
            "ville",
            sa.String(38),
            nullable=False,
            comment="38 caractères selon norme postale Afnor RNVP",
        ),
        sa.Column(
            "code_postal",
            sa.String(10),
            comment="10 caractères correspond à la longueur maximal de zip-code connu",
        ),
        sa.Column("pays", sa.String(38), comment="38 caractères selon norme postale Afnor RNVP"),
        sa.Column("date_debut", sa.Date(), nullable=False),
        sa.Column("date_fin", sa.Date(), nullable=False),
        sa.Column("nature", sa.String(50), nullable=False),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.Column("id_enseignant", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_stage_as_enseignant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_stage_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_stage"),
        sa.Index("FK_stage_as_enseignant", "id_enseignant"),
        sa.Index("FK_stage_as_etudiant", "id_etudiant"),
        sa.Index("SECONDARY", "entreprise", "intitulé", unique=True),
    )
