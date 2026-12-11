"""Tables SQLAlchemy du groupe lnm_people."""

import sqlalchemy as sa
from sqlalchemy.dialects import mysql


def register(metadata: sa.MetaData) -> None:
    sa.Table(
        "LNM_account_activation",
        metadata,
        sa.Column(
            "id_account_activation",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("token_digest", sa.CHAR(64), nullable=False),
        sa.Column("login", sa.String(100), nullable=False),
        sa.Column("id_administratif", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime()),
        sa.ForeignKeyConstraint(
            ["id_administratif"],
            ["LNM_administratif.id_administratif"],
            name="fk_activation_administratif",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id_account_activation"),
        sa.Index("SECONDARY", "token_digest", unique=True),
        sa.Index("fk_activation_administratif", "id_administratif"),
        sa.Index("idx_account_activation_login", "login"),
    )
    sa.Table(
        "LNM_administratif",
        metadata,
        sa.Column(
            "id_administratif", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("nom", sa.String(25), nullable=False),
        sa.Column("prenom", sa.String(25), nullable=False),
        sa.Column("mail", sa.String(50), nullable=False),
        sa.Column("login", sa.String(50)),
        sa.Column("intern_account", mysql.TINYINT(), nullable=False, server_default=sa.text("'1'")),
        sa.Column("password", sa.String(100)),
        sa.Column("password_updated", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
        sa.PrimaryKeyConstraint("id_administratif"),
        sa.Index("SECONDARY", "nom", "prenom", unique=True),
        sa.Index("loggin", "login", unique=True),
        sa.Index("mail", "mail", unique=True),
    )
    sa.Table(
        "LNM_administratif_as_role",
        metadata,
        sa.Column("id_administratif", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_role", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_administratif"],
            ["LNM_administratif.id_administratif"],
            name="FK_administratif_as_role_as_administratif",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_role"],
            ["LNM_role.id_role"],
            name="FK_administratif_as_role_as_role",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_administratif", "id_role"),
        sa.Index("FK_administratif_as_role_as_role", "id_role"),
        sa.Index("SECONDARY", "id_administratif", "id_role", unique=True),
    )
    sa.Table(
        "LNM_enseignant",
        metadata,
        sa.Column(
            "id_enseignant", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("prenom", sa.String(25), nullable=False),
        sa.Column("nom", sa.String(25), nullable=False),
        sa.Column("mail", sa.String(50)),
        sa.Column("login", sa.String(50)),
        sa.Column("intern_account", mysql.TINYINT(), nullable=False, server_default=sa.text("'1'")),
        sa.Column("password", sa.String(100)),
        sa.Column("password_updated", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
        sa.Column(
            "statut",
            sa.Enum("permanent", "vacataire"),
            nullable=False,
            server_default=sa.text("'permanent'"),
        ),
        sa.Column("id_discipline", sa.Integer()),
        sa.Column("composante", sa.String(25)),
        sa.Column(
            "service statutaire", sa.Integer(), nullable=False, server_default=sa.text("'192'")
        ),
        sa.Column("decharge", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
        sa.Column(
            "HCAutorisees",
            mysql.TINYINT(display_width=1),
            nullable=False,
            server_default=sa.text("'1'"),
        ),
        sa.Column("commentaire", sa.String(150)),
        sa.ForeignKeyConstraint(
            ["id_discipline"],
            ["MAQUETTE_discipline.id_discipline"],
            name="FK_enseignant_as_discipline",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_enseignant"),
        sa.Index("FK_enseignant_as_discipline", "id_discipline"),
        sa.Index("SECONDARY", "prenom", "nom", unique=True),
        sa.Index("loggin", "login", unique=True),
        sa.Index("mail", "mail", unique=True),
    )
    sa.Table(
        "LNM_enseignant_as_role",
        metadata,
        sa.Column("id_enseignant", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_role", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="FK_enseignant_as_role_as_enseignant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_role"],
            ["LNM_role.id_role"],
            name="FK_enseignant_as_role_as_role",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_enseignant", "id_role"),
        sa.Index("FK_enseignant_as_role_as_role", "id_role"),
        sa.Index("SECONDARY", "id_enseignant", "id_role", unique=True),
    )
    sa.Table(
        "LNM_enseignant_responsabilite_dimensions",
        metadata,
        sa.Column(
            "id_enseignant_responsabilite_dimensions",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_enseignant_responsabilites", sa.Integer(), nullable=False),
        sa.Column("dimension", sa.String(50), nullable=False),
        sa.Column("valeur", sa.String(100), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_enseignant_responsabilites"],
            ["LNM_enseignant_responsabilites.id_enseignant_responsabilites"],
            name="LNM_enseignant_responsabilite_dimensions_ibfk_1",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id_enseignant_responsabilite_dimensions"),
        sa.Index("SECONDARY", "id_enseignant_responsabilites", "dimension", unique=True),
    )
    sa.Table(
        "LNM_enseignant_responsabilites",
        metadata,
        sa.Column(
            "id_enseignant_responsabilites",
            sa.Integer(),
            primary_key=True,
            nullable=False,
            autoincrement=True,
        ),
        sa.Column("id_enseignant", sa.Integer(), nullable=False),
        sa.Column("id_responsabilite", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_enseignant"],
            ["LNM_enseignant.id_enseignant"],
            name="LNM_enseignant_responsabilites_ibfk_1",
        ),
        sa.ForeignKeyConstraint(
            ["id_responsabilite"],
            ["LNM_responsabilite.id_responsabilite"],
            name="LNM_enseignant_responsabilites_ibfk_2",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_enseignant_responsabilites"),
        sa.Index("SECONDARY", "id_enseignant", "id_responsabilite", unique=True),
        sa.Index("id_responsabilite", "id_responsabilite"),
    )
    sa.Table(
        "LNM_etudiant",
        metadata,
        sa.Column(
            "id_etudiant", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("nom", sa.String(25), nullable=False),
        sa.Column("prenom", sa.String(25), nullable=False),
        sa.Column("mail", sa.String(50), nullable=False),
        sa.Column("login", sa.String(50)),
        sa.Column("intern_account", mysql.TINYINT(), nullable=False, server_default=sa.text("'1'")),
        sa.Column("password", sa.String(100)),
        sa.Column("password_updated", sa.Integer(), nullable=False, server_default=sa.text("'0'")),
        sa.Column("id_promo", sa.Integer(), nullable=False),
        sa.Column("id_origine", sa.Integer()),
        sa.Column(
            "mobility_completed",
            mysql.TINYINT(display_width=1),
            nullable=False,
            server_default=sa.text("'0'"),
        ),
        sa.Column("mobility_note", sa.Integer()),
        sa.Column("mobility_z_score", sa.Float()),
        sa.ForeignKeyConstraint(
            ["id_origine"],
            ["LNM_origine.id_origine"],
            name="FK_etudiant_as_origine",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_promo"],
            ["LNM_promo.id_promo"],
            name="FK_etudiant_as_promo",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_etudiant"),
        sa.Index("FK_etudiant_as_origine", "id_origine"),
        sa.Index("FK_etudiant_as_promo", "id_promo"),
        sa.Index("SECONDARY", "nom", "prenom", unique=True),
        sa.Index("loggin", "login", unique=True),
        sa.Index("mail", "mail", unique=True),
    )
    sa.Table(
        "LNM_etudiant_as_groupe",
        metadata,
        sa.Column("id_etudiant", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("id_groupe", sa.Integer(), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(
            ["id_etudiant"],
            ["LNM_etudiant.id_etudiant"],
            name="FK_etudiant_as_groupe_as_etudiant",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["id_groupe"],
            ["LNM_groupe.id_groupe"],
            name="FK_etudiant_as_groupe_as_groupe",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id_etudiant", "id_groupe"),
        sa.Index("FK_etudiant_as_groupe_as_groupe", "id_groupe"),
        sa.Index("SECONDARY", "id_etudiant", "id_groupe", unique=True),
    )
    sa.Table(
        "LNM_responsabilite",
        metadata,
        sa.Column(
            "id_responsabilite", sa.Integer(), primary_key=True, nullable=False, autoincrement=True
        ),
        sa.Column("type_objet", sa.String(50), nullable=False),
        sa.PrimaryKeyConstraint("id_responsabilite"),
        sa.Index("SECONDARY", "type_objet", unique=True),
    )
    sa.Table(
        "LNM_role",
        metadata,
        sa.Column("id_role", sa.Integer(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column("role", sa.String(50), nullable=False),
        sa.PrimaryKeyConstraint("id_role"),
        sa.Index("SECONDARY", "role", unique=True),
    )
