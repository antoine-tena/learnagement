"""Tables SQLAlchemy du groupe maquette."""

import sqlalchemy as sa
from sqlalchemy.dialects import mysql


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "MAQUETTE_dependance_sequence",
        metadata,
        sa.Column("id_sequence_prev", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_sequence_next", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_sequence_next"],
            ["MAQUETTE_module_sequence.id_module_sequence"],
            name="FK_dependance_sequence_as_module_sequencage_next",
            ondelete="CASCADE",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_sequence_prev"],
            ["MAQUETTE_module_sequence.id_module_sequence"],
            name="FK_dependance_sequence_as_module_sequencage_prev",
            ondelete="CASCADE",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_sequence_prev", "id_sequence_next"),
        sa.Index("FK_dependance_sequence_as_module_sequencage_next", "id_sequence_next"),
        sa.Index("SECONDARY", "id_sequence_prev", "id_sequence_next", unique=True),
    )
    sa.Table(
        "MAQUETTE_discipline",
        metadata,
        sa.Column(
            "id_discipline", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("nom", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id_discipline"),
        sa.Index("SECONDARY", "nom", unique=True),
    )
    sa.Table(
        "MAQUETTE_learning_unit",
        metadata,
        sa.Column(
            "id_learning_unit", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("learning_unit_code", sa.String(10), nullable=False),
        sa.Column("learning_unit_name", sa.String(50), nullable=False),
        sa.Column("id_promo", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_promo"],
            ["LNM_promo.id_promo"],
            name="FK_learning_unit_as_promo",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_learning_unit"),
        sa.Index("FK_learning_unit_as_promo", "id_promo"),
        sa.Index("SECONDARY", "learning_unit_code", "id_promo", unique=True),
    )
    sa.Table(
        "MAQUETTE_module",
        metadata,
        sa.Column("id_module", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("code_module", sa.String(20), nullable=False),
        sa.Column("nom", sa.String(80), nullable=False),
        sa.Column("ECTS", sa.Numeric(10, 1)),
        sa.Column("id_discipline", sa.Integer(), nullable=False),
        sa.Column("id_semestre", mysql.TINYINT(), nullable=False),
        sa.Column("hCM", sa.Float()),
        sa.Column("hTD", sa.Float()),
        sa.Column("hTP", sa.Float()),
        sa.Column("hPROJ", sa.Float()),
        sa.Column("hPersonnelle", sa.Float()),
        sa.Column("id_responsable", sa.Integer()),
        sa.Column("commentaire", sa.Text()),
        sa.ForeignKeyConstraint(
            ["id_discipline"],
            ["MAQUETTE_discipline.id_discipline"],
            name="FK_module_as_discipline",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_responsable"], ["LNM_enseignant.id_enseignant"], name="FK_module_as_enseignant"
        ),
        sa.ForeignKeyConstraint(
            ["id_responsable"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_module_as_responsable",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_semestre"], ["LNM_semestre.id_semestre"], name="FK_module_as_semestre"
        ),
        sa.PrimaryKeyConstraint("id_module"),
        sa.Index("FK_module_as_discipline", "id_discipline"),
        sa.Index("FK_module_as_enseignant", "id_responsable"),
        sa.Index("FK_module_as_semestre", "id_semestre"),
        sa.Index("SECONDARY", "code_module", unique=True),
    )
    sa.Table(
        "MAQUETTE_module_as_learning_unit",
        metadata,
        sa.Column("id_module", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_learning_unit", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_learning_unit"],
            ["MAQUETTE_learning_unit.id_learning_unit"],
            name="FK_module_as_learning_unit_as_learning_unit",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module"],
            ["MAQUETTE_module.id_module"],
            name="FK_module_as_learning_unit_as_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_module", "id_learning_unit"),
        sa.Index("FK_module_as_learning_unit_as_learning_unit", "id_learning_unit"),
        sa.Index("SECONDARY", "id_module", "id_learning_unit", unique=True),
    )
    sa.Table(
        "MAQUETTE_module_sequencage",
        metadata,
        sa.Column(
            "id_module_sequencage",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_module", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.Integer(), nullable=False),
        sa.Column("id_seance_type", sa.Integer()),
        sa.Column("id_groupe_type", sa.Integer(), nullable=False),
        sa.Column("duree_h", sa.Numeric(10, 1), nullable=False),
        sa.Column("id_intervenant_principal", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["id_groupe_type"],
            ["LNM_groupe_type.id_groupe_type"],
            name="FK_module_sequencage_as_groupe_type",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_intervenant_principal"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_module_sequencage_as_intervenant_principal",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module"],
            ["MAQUETTE_module.id_module"],
            name="FK_module_sequencage_as_module",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_seance_type"],
            ["LNM_seance_type.id_seance_type"],
            name="FK_module_sequencage_as_seanceType",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_module_sequencage"),
        sa.Index("FK_module_sequencage_as_groupe_type", "id_groupe_type"),
        sa.Index("FK_module_sequencage_as_intervenant_principal", "id_intervenant_principal"),
        sa.Index("FK_module_sequencage_as_seanceType", "id_seance_type"),
        sa.Index(
            "SECONDARY", "id_module", "id_seance_type", "id_groupe_type", "duree_h", unique=True
        ),
    )
    sa.Table(
        "MAQUETTE_module_sequence",
        metadata,
        sa.Column(
            "id_module_sequence", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("id_module_sequencage", sa.Integer()),
        sa.Column("numero_ordre", sa.Integer()),
        sa.Column("id_intervenant_principal", sa.Integer()),
        sa.Column("commentaire", sa.Text()),
        sa.ForeignKeyConstraint(
            ["id_intervenant_principal"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_module_sequence_as_enseignant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_module_sequencage"],
            ["MAQUETTE_module_sequencage.id_module_sequencage"],
            name="FK_module_sequence_as_module_sequencage",
            ondelete="CASCADE",
            onupdate="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id_module_sequence"),
        sa.Index("FK_module_sequence_as_enseignant", "id_intervenant_principal"),
        sa.Index("SECONDARY", "id_module_sequencage", "numero_ordre", unique=True),
    )
