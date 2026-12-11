"""Tables SQLAlchemy du groupe lnm_core."""

import sqlalchemy as sa
from sqlalchemy.dialects import mysql


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "LNM_calendar",
        metadata,
        sa.Column(
            "id_calendar", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("url_name", sa.String(255), nullable=False),
        sa.Column("id_etudiant", sa.Integer()),
        sa.Column("id_enseignant", sa.Integer()),
        sa.Column("id_administratif", sa.Integer()),
        sa.Column("url", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_administratif"],
            ["LNM_administratif.id_administratif"],
            name="fk_cal_administratif",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="fk_cal_enseignant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="fk_cal_etudiant",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id_calendar"),
        sa.Index(
            "SECONDARY", "url_name", "id_etudiant", "id_enseignant", "id_administratif", unique=True
        ),
        sa.Index("id_administratif", "id_administratif", unique=True),
        sa.Index("id_enseignant", "id_enseignant", unique=True),
        sa.Index("id_etudiant", "id_etudiant", unique=True),
    )
    sa.Table(
        "LNM_evaluation_type",
        metadata,
        sa.Column(
            "id_evaluation_type", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("evaluation_name", sa.String(50), nullable=False),
        sa.Column("heighest_value", sa.String(15), nullable=False),
        sa.Column("lowest_value", sa.String(15), nullable=False),
        sa.Column("valudation_value", sa.String(15), nullable=False),
        sa.Column("ordered_allowed_values", sa.Text()),
        sa.Column("ordered_value_descriptions", sa.Text()),
        sa.PrimaryKeyConstraint("id_evaluation_type"),
        sa.Index("SECONDARY", "evaluation_name", unique=True),
    )
    sa.Table(
        "LNM_filiere",
        metadata,
        sa.Column("id_filiere", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("nom_filiere", sa.String(11), nullable=False),
        sa.Column("nom_long", sa.String(50)),
        sa.Column("id_responsable", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["id_responsable"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_filiere_as_responsable",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_filiere"),
        sa.Index("FK_filiere_as_responsable", "id_responsable"),
        sa.Index("SECONDARY", "nom_filiere", unique=True),
    )
    sa.Table(
        "LNM_groupe",
        metadata,
        sa.Column("id_groupe", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("nom_groupe", sa.String(20), nullable=False),
        sa.Column("id_promo", sa.Integer(), nullable=False),
        sa.Column("id_groupe_type", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_groupe_type"],
            ["LNM_groupe_type.id_groupe_type"],
            name="FK_groupe_as_groupe_type",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_promo"],
            ["LNM_promo.id_promo"],
            name="FK_groupe_as_promo",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_groupe"),
        sa.Index("FK_groupe_as_groupe_type", "id_groupe_type"),
        sa.Index("FK_groupe_as_promo", "id_promo"),
        sa.Index("SECONDARY", "nom_groupe", unique=True),
    )
    sa.Table(
        "LNM_groupe_type",
        metadata,
        sa.Column("id_groupe_type", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("groupe_type", sa.String(10), nullable=False),
        sa.Column("commentaire", sa.String(50)),
        sa.PrimaryKeyConstraint("id_groupe_type"),
        sa.Index("SECONDARY", "groupe_type", unique=True),
    )
    sa.Table(
        "LNM_origine",
        metadata,
        sa.Column("id_origine", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("nom_etablissement", sa.String(50), nullable=False),
        sa.Column("nom_formation", sa.String(50)),
        sa.Column("mail", sa.String(50)),
        sa.PrimaryKeyConstraint("id_origine"),
        sa.Index("SECONDARY", "nom_etablissement", "nom_formation", unique=True),
    )
    sa.Table(
        "LNM_promo",
        metadata,
        sa.Column("id_promo", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("id_filiere", sa.Integer()),
        sa.Column("id_statut", sa.Integer()),
        sa.Column("annee", sa.Integer(), nullable=False),
        sa.Column("parcour", sa.String(25)),
        sa.Column("site", sa.String(25), nullable=False),
        sa.Column("nbGroupeCM", sa.Integer(), nullable=False, server_default=sa.text("'1'")),
        sa.Column("nbGroupeTD", sa.Integer(), nullable=False),
        sa.Column("nbGroupeTP", sa.Integer(), nullable=False),
        sa.Column("id_responsable", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["id_filiere"],
            ["LNM_filiere.id_filiere"],
            name="FK_promo_as_filiere",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_responsable"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_promo_as_responsable",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_statut"],
            ["LNM_statut.id_statut"],
            name="FK_promo_as_statut",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_promo"),
        sa.Index("FK_promo_as_responsable", "id_responsable"),
        sa.Index("FK_promo_as_statut", "id_statut"),
        sa.Index("SECONDARY", "id_filiere", "id_statut", "annee", "site", "parcour", unique=True),
    )
    sa.Table(
        "LNM_seance_type",
        metadata,
        sa.Column("id_seance_type", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("commentaire", sa.String(50)),
        sa.PrimaryKeyConstraint("id_seance_type"),
        sa.Index("SECONDARY", "type", unique=True),
    )
    sa.Table(
        "LNM_semestre",
        metadata,
        sa.Column("id_semestre", mysql.TINYINT(), primary_key=True, nullable=False),
        sa.Column("semestre", sa.String(3), nullable=False),
        sa.PrimaryKeyConstraint("id_semestre"),
        sa.Index("SECONDARY", "semestre", unique=True),
    )
    sa.Table(
        "LNM_statut",
        metadata,
        sa.Column("id_statut", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("nom_statut", sa.String(10), nullable=False),
        sa.Column("Description", sa.String(100), nullable=False),
        sa.PrimaryKeyConstraint("id_statut"),
        sa.Index("SECONDARY", "nom_statut", unique=True),
    )
    sa.Table(
        "LNM_universite",
        metadata,
        sa.Column(
            "id_universite", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("nom", sa.String(250), nullable=False),
        sa.Column("nom_court", sa.String(50), nullable=False),
        sa.Column("ville", sa.String(50), nullable=False),
        sa.Column("adresse", sa.String(250)),
        sa.Column("pays", sa.String(50), nullable=False),
        sa.Column("site_web", sa.String(150)),
        sa.Column("latitude", sa.Double()),
        sa.Column("longitude", sa.Double()),
        sa.Column("langues", sa.String(50)),
        sa.Column("commentaire", sa.String(250)),
        sa.Column(
            "critere_academique", sa.Integer(), nullable=False, server_default=sa.text("'0'")
        ),
        sa.Column(
            "integration_et_vie_sociale",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("'0'"),
        ),
        sa.Column(
            "logement_et_vie_quotidienne",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("'0'"),
        ),
        sa.Column(
            "organisation_et_demarches", sa.Integer(), nullable=False, server_default=sa.text("'0'")
        ),
        sa.Column(
            "experience_globale", sa.Integer(), nullable=False, server_default=sa.text("'0'")
        ),
        sa.Column(
            "nombre_d_evaluations", sa.Integer(), nullable=False, server_default=sa.text("'0'")
        ),
        sa.PrimaryKeyConstraint("id_universite"),
        sa.Index("SECONDARY", "nom_court", unique=True),
        sa.Index("nom", "nom", unique=True),
    )
    sa.Table(
        "LNM_universite_as_promo",
        metadata,
        sa.Column("id_universite", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_promo", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("nombre_places", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_promo"],
            ["LNM_promo.id_promo"],
            name="FK_universite_as_promo_as_promo",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_universite"],
            ["LNM_universite.id_universite"],
            name="FK_universite_as_promo_as_universite",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_universite", "id_promo"),
        sa.Index("FK_universite_as_promo_as_promo", "id_promo"),
        sa.Index("SECONDARY", "id_universite", "id_promo", "nombre_places", unique=True),
    )
