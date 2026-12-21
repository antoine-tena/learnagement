"""Les comptes fictifs ont les rôles vérifiés par l'API et des notes pour tester."""

from launcher.fake_data import FakeDataSize, generate
from launcher.fake_data.accounts import STAFF_ACCOUNTS, TEACHER_ACCOUNTS
from launcher.fake_data.public_set import ApiRole


def test_demo_accounts_use_api_role_names() -> None:
    roles_by_login = {
        account.mail_local_part: account.role.value
        for account in (*TEACHER_ACCOUNTS, *STAFF_ACCOUNTS)
        if account.role is not None
    }
    assert roles_by_login["etudes.demo"] == "responsable_etudes"
    assert roles_by_login["entreprises.demo"] == "responsable_stages"
    assert roles_by_login["international.demo"] == "relations_internationales"


def test_generated_sql_inserts_api_roles_and_evaluations() -> None:
    sql = generate(FakeDataSize.SMALL)
    assert "INSERT IGNORE INTO `LNM_role` (`role`)" in sql
    for role in ApiRole:
        assert f"'{role.value}'" in sql
    assert "UPDATE `MAQUETTE_module` SET `id_responsable`" in sql
    assert "INSERT IGNORE INTO `ETU_classical_evaluation`" in sql
    assert "INSERT IGNORE INTO `ETU_competence_evaluation`" in sql


def test_fake_grades_have_half_points() -> None:
    assert "+ MOD(e.`id_etudiant` + m.`id_module`, 2) * 0.5," in generate(FakeDataSize.SMALL)
