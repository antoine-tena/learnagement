"""Comptes de démonstration du jeu fictif (`launcher/fake_data/accounts.py`)."""

from dataclasses import dataclass

TEST_PASSWORD = "learnagement-fictif"
FAKE_MAIL_DOMAIN = "example.org"


@dataclass(frozen=True)
class DemoAccount:
    """Un compte de démonstration : email et rôle attendu."""

    email: str
    role: str


DEMO_ACCOUNTS: tuple[DemoAccount, ...] = (
    DemoAccount(f"etudiant.demo@{FAKE_MAIL_DOMAIN}", "etudiant"),
    DemoAccount(f"enseignant.demo@{FAKE_MAIL_DOMAIN}", "enseignant"),
    DemoAccount(f"entreprises.demo@{FAKE_MAIL_DOMAIN}", "enseignant"),
    DemoAccount(f"etudes.demo@{FAKE_MAIL_DOMAIN}", "administratif"),
    DemoAccount(f"international.demo@{FAKE_MAIL_DOMAIN}", "administratif"),
    DemoAccount(f"scolarite.demo@{FAKE_MAIL_DOMAIN}", "administratif"),
)
