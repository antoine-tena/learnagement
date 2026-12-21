import pytest
from conftest import USERS_CODE, Report, Sandbox
from student_branches import main
from student_branches_moves import migration_number

CHANGED_USERS_CODE = USERS_CODE.replace("return 3", "return 33")


def test_renamed_file_is_followed_without_false_conflict(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})

    output = report()

    assert "non examinée" in output
    assert "backend/users.py -> app/api/users.py" in output
    assert "non reprise" in output
    assert "conflits prévisibles" not in output


def test_new_file_of_a_moved_folder_is_placed(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/roles", {"backend/roles.py": "ROLES = ()\n"})

    assert "backend/roles.py -> app/api/roles.py (fichier neuf)" in report()


def test_change_on_both_sides_is_a_conflict(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})
    ours = USERS_CODE.replace("return 3", "return 333")
    sandbox.commit(sandbox.fork, "notre version", {"app/api/users.py": ours})

    assert "conflits prévisibles (1) :\n    app/api/users.py" in report()


def test_taken_migration_number_is_reported(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/map", {"db/sql/V0.2.0_map.sql": "ALTER TABLE a ADD c INT;\n"})
    ours = {"database/migrations/V0.2.0__ours.sql": "ALTER TABLE a ADD d INT;\n"}
    sandbox.commit(sandbox.fork, "notre migration", ours)

    output = report()

    assert "numéros de migration déjà pris (1)" in output
    assert "déjà pris par database/migrations/V0.2.0__ours.sql" in output


def test_migration_numbers_ignore_trailing_zeros() -> None:
    assert migration_number("db/sql/V0.5_map.sql") == migration_number("V0.5.0__map.sql")
    assert migration_number("db/sql/R__triggers.sql") is None


def test_marked_branch_disappears_then_returns_when_it_advances(
    sandbox: Sandbox, report: Report
) -> None:
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})
    report()
    report("--mark", "feature/users", "--decision", "écartée : déjà fait autrement")

    hidden = report()
    shown_with_all = report("--all")
    sandbox.student_commit("feature/users", {"backend/roles.py": "ROLES = ()\n"})
    after_advance = report()

    assert "feature/users" not in hidden
    assert "masquées : 1" in hidden
    assert "traitée : écartée : déjà fait autrement" in shown_with_all
    assert "a avancé depuis" in after_advance


def test_commit_cited_by_our_history_is_taken_over(sandbox: Sandbox, report: Report) -> None:
    sha = sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})
    ours = {"app/api/users.py": CHANGED_USERS_CODE.replace("return 4", "return 44")}
    sandbox.commit(sandbox.fork, f"reprendre\n\nRepris de {sha[:8]} (Camille).", ours)

    output = report()

    assert "commits absents chez nous : 1 ; reprise\n" in output + "\n"
    assert "à reprendre" not in output


def test_same_content_on_our_side_is_taken_over(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})
    sandbox.commit(sandbox.fork, "à la main", {"app/api/users.py": CHANGED_USERS_CODE})

    assert "à reprendre" not in report()


def test_no_email_address_is_printed_or_recorded(
    sandbox: Sandbox, report: Report, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_AUTHOR_NAME", "eleve@example.org")
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})

    assert "@example.org" not in report("--full")
    refused = ["--mark", "feature/users", "--decision", "vu avec eleve@example.org"]
    assert main(["--base", "develop", *refused]) == 1
    assert not (sandbox.fork / ".github/student-branches.toml").exists()


def test_nothing_is_written_upstream(sandbox: Sandbox, report: Report) -> None:
    sandbox.student_commit("feature/users", {"backend/users.py": CHANGED_USERS_CODE})
    before = sandbox.git(sandbox.upstream, "show-ref")

    report()

    assert sandbox.git(sandbox.upstream, "show-ref") == before
    assert sandbox.git(sandbox.fork, "status", "--porcelain") == ""
