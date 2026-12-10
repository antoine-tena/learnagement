"""Tables SQLAlchemy du groupe mob."""

import sqlalchemy as sa
from sqlalchemy.dialects import mysql


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "MOB_assignment",
        metadata,
        sa.Column(
            "id_assignment", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.Column("id_partner_university", sa.Integer(), nullable=False),
        sa.Column("id_semestre", mysql.TINYINT(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "accepted", "declined"),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_assignment_etudiant",
            ondelete="CASCADE",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_partner_university"],
            ["MOB_partner_university.id_partner_university"],
            name="FK_assignment_partner_university",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_semestre"],
            ["LNM_semestre.id_semestre"],
            name="FK_assignment_semestre",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_assignment"),
        sa.Index("FK_assignment_partner_university", "id_partner_university"),
        sa.Index("FK_assignment_semestre", "id_semestre"),
        sa.Index("SECONDARY", "id_etudiant", "id_partner_university", "id_semestre", unique=True),
        sa.Index("UX_assignment_etudiant", "id_etudiant", unique=True),
    )
    sa.Table(
        "MOB_filiere_quotas",
        metadata,
        sa.Column("id_quota", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("id_filiere", sa.Integer(), nullable=False),
        sa.Column("annee_scolaire", sa.String(20), nullable=False),
        sa.Column("id_semestre", sa.Integer(), nullable=False),
        sa.Column("places", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_filiere"], ["LNM_filiere.id_filiere"], name="fk_mob_filiere_quotas_filiere"
        ),
        sa.PrimaryKeyConstraint("id_quota"),
        sa.Index("SECONDARY", "id_filiere", "annee_scolaire", "id_semestre", unique=True),
    )
    sa.Table(
        "MOB_partner_university",
        metadata,
        sa.Column(
            "id_partner_university",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("name", sa.String(250), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("country", sa.String(100), nullable=False),
        sa.Column("max_places", sa.Integer()),
        sa.Column("address", sa.String(190)),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=False),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=False),
        sa.Column("website", sa.String(255)),
        sa.Column("languages", sa.String(100)),
        sa.Column("S8_total_places", sa.Integer()),
        sa.Column("S9_total_places", sa.Integer()),
        sa.Column("S8_remaining_places", sa.Integer()),
        sa.Column("S9_remaining_places", sa.Integer()),
        sa.Column("note_min", sa.Numeric(4, 2)),
        sa.Column("type", sa.String(50)),
        sa.Column("link_to_info", sa.String(250)),
        sa.PrimaryKeyConstraint("id_partner_university"),
        sa.Index("SECONDARY", "code", unique=True),
        sa.Index("ux_name_country", "name", "country", unique=True),
    )
    sa.Table(
        "MOB_partner_university_places",
        metadata,
        sa.Column("id_partner_university", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_filiere", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("annee", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("number_of_places", sa.Integer(), nullable=False),
        sa.Column("remaining_places", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["id_filiere"],
            ["LNM_filiere.id_filiere"],
            name="FK_partner_university_places_as_filiere",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_partner_university"],
            ["MOB_partner_university.id_partner_university"],
            name="FK_partner_university_places_as_partner_university",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_partner_university", "id_filiere", "annee"),
        sa.Index("FK_partner_university_places_as_filiere", "id_filiere"),
        sa.Index("SECONDARY", "id_partner_university", "id_filiere", "annee", unique=True),
    )
    sa.Table(
        "MOB_wishes",
        metadata,
        sa.Column("id_wish", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("id_etudiant", sa.Integer(), nullable=False),
        sa.Column("id_partner_university", sa.Integer(), nullable=False),
        sa.Column("id_semestre", mysql.TINYINT(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("submission_date", sa.DateTime()),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_wishes_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_partner_university"],
            ["MOB_partner_university.id_partner_university"],
            name="FK_wishes_as_partner_university",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_semestre"],
            ["LNM_semestre.id_semestre"],
            name="FK_wishes_as_semestre",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_wish"),
        sa.Index("FK_wishes_as_etudiant", "id_etudiant"),
        sa.Index("FK_wishes_as_partner_university", "id_partner_university"),
        sa.Index("FK_wishes_as_semestre", "id_semestre"),
        sa.Index("SECONDARY", "id_etudiant", "priority", unique=True),
    )
