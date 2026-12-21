"""Le texte affiché dans le terminal ; aucune adresse mail n'en sort."""

from student_branches_report import BranchReport
from student_branches_tracking import EMAIL_PATTERN

LISTED_LINES_MAX_COUNT = 12


def section(title: str, lines: list[str], is_full: bool) -> list[str]:
    if not lines:
        return []
    shown = lines if is_full else lines[:LISTED_LINES_MAX_COUNT]
    hidden_count = len(lines) - len(shown)
    rest = [f"    … et {hidden_count} autres (--full)"] if hidden_count else []
    return [f"  {title} ({len(lines)}) :", *(f"    {line}" for line in shown), *rest]


def examination(report: BranchReport, entry: dict[str, str] | None) -> str:
    if entry is None:
        return "non examinée"
    if entry["sha"] == report.sha:
        return f"traitée : {entry['decision']}"
    return f"a avancé depuis {entry['sha'][:8]} (alors : {entry['decision']})"


def render_branch(report: BranchReport, entry: dict[str, str] | None, is_full: bool) -> str:
    lines = [
        f"{report.name} — {examination(report, entry)}",
        f"  dernier commit : {report.sha[:8]}, {report.date}, {report.author}",
        f"  commits absents chez nous : {report.absent_count} ; {report.status}",
    ]
    if report.error:
        lines.append(f"  comparaison impossible : {report.error}")
    if not report.is_taken_over:
        commits = [" ".join(commit) for commit in report.missing_commits]
        lines += section("à reprendre", commits, is_full)
        lines += section("numéros de migration déjà pris", report.taken_migrations, is_full)
        lines += section("conflits prévisibles", report.conflicts, is_full)
        lines += section("déplacés chez nous", report.moved_files, is_full)
        lines += section("fichiers qu'un merge changerait", report.merge_changes, is_full)
    return "\n".join(lines)


def render(
    reports: list[BranchReport],
    tracking: dict[str, dict[str, str]],
    base: str,
    should_show_all: bool,
    is_full: bool,
) -> str:
    treated = {r.name for r in reports if tracking.get(r.name, {}).get("sha") == r.sha}
    hidden = set() if should_show_all else treated
    included = [r.name for r in reports if not r.absent_count and r.name not in hidden]
    blocks = [
        render_branch(report, tracking.get(report.name), is_full)
        for report in reports
        if report.absent_count and report.name not in hidden
    ]
    if included:
        blocks.append(f"Entièrement dans {base} : {', '.join(included)}")
    if hidden:
        blocks.append(f"Traitées et inchangées, masquées : {len(hidden)} (--all pour les voir)")
    return EMAIL_PATTERN.sub("<adresse>", "\n\n".join(blocks) or "Aucune branche.")
