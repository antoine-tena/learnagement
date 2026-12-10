"""Tables SQLAlchemy du groupe apc."""

import sqlalchemy as sa


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "APC_apprentissage_critique",
        metadata,
        sa.Column(
            "id_apprentissage_critique",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_niveau", sa.Integer(), nullable=False),
        sa.Column("libelle_apprentissage", sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_niveau"],
            ["APC_niveau.id_niveau"],
            name="FK_apprentissage_critique_as_niveau",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_apprentissage_critique"),
        sa.Index("FK_apprentissage_critique_as_niveau", "id_niveau"),
        sa.Index("SECONDARY", "libelle_apprentissage", unique=True),
    )
    sa.Table(
        "APC_apprentissage_critique_as_module",
        metadata,
        sa.Column("id_apprentissage_critique", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_module", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "type_lien",
            sa.Enum("Requis", "Recommandé", "Complémentaire"),
            nullable=False,
            server_default=sa.text("'Requis'"),
        ),
        sa.ForeignKeyConstraint(
            ["id_apprentissage_critique"],
            ["APC_apprentissage_critique.id_apprentissage_critique"],
            name="FK_apprentissage_critique_as_module_as_apprentissage_critique",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module"],
            ["MAQUETTE_module.id_module"],
            name="FK_apprentissage_critique_as_module_as_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_apprentissage_critique", "id_module"),
        sa.Index("FK_apprentissage_critique_as_module_as_module", "id_module"),
        sa.Index("SECONDARY", "id_apprentissage_critique", "id_module", unique=True),
    )
    sa.Table(
        "APC_competence",
        metadata,
        sa.Column(
            "id_competence", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("libelle_competence", sa.String(255), nullable=False),
        sa.Column("code_competence", sa.String(25), nullable=False),
        sa.Column("description", sa.String(255)),
        sa.PrimaryKeyConstraint("id_competence"),
        sa.Index("SECONDARY", "code_competence", unique=True),
    )
    sa.Table(
        "APC_competence_as_filiere_as_statut",
        metadata,
        sa.Column("id_competence", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_filiere", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_competence"],
            ["APC_competence.id_competence"],
            name="FK_competence_as_filiere_2_competence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_filiere"],
            ["LNM_filiere.id_filiere"],
            name="FK_competence_as_filiere_2_filiere",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_competence", "id_filiere"),
        sa.Index("SECONDARY", "id_competence", "id_filiere", unique=True),
        sa.Index("competence_as_filiere_as_statut_2_filiere", "id_filiere"),
    )
    sa.Table(
        "APC_composante_essentielle",
        metadata,
        sa.Column(
            "id_composante_essentielle",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_competence", sa.Integer(), nullable=False),
        sa.Column("libelle_composante_essentielle", sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_competence"],
            ["APC_competence.id_competence"],
            name="FK_composante_essentielle_as_competence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_composante_essentielle"),
        sa.Index("FK_composante_essentielle_as_competence", "id_competence"),
        sa.Index("SECONDARY", "libelle_composante_essentielle", unique=True),
    )
    sa.Table(
        "APC_niveau",
        metadata,
        sa.Column("id_niveau", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("id_competence", sa.Integer(), nullable=False),
        sa.Column("niveau", sa.Integer(), nullable=False),
        sa.Column("libelle_niveau", sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_competence"],
            ["APC_competence.id_competence"],
            name="FK_niveau_as_competence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_niveau"),
        sa.Index("SECONDARY", "id_competence", "niveau", unique=True),
    )
    sa.Table(
        "APC_situation_professionnelle",
        metadata,
        sa.Column(
            "id_situation_professionnelle",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_competence", sa.Integer(), nullable=False),
        sa.Column("libelle_situation", sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_competence"],
            ["APC_competence.id_competence"],
            name="FK_situation_professionnelle_as_competence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_situation_professionnelle"),
        sa.Index("FK_situation_professionnelle_as_competence", "id_competence"),
        sa.Index("SECONDARY", "id_competence", "libelle_situation", unique=True),
    )
