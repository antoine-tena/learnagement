"""Compare chaque branche d'upstream à notre branche d'intégration."""

import re

from student_branches_git import Git
from student_branches_moves import moved_files, taken_numbers
from student_branches_report import BranchReport

# La ligne que le fork écrit dans un commit qui reprend le travail de quelqu'un.
TAKEN_OVER_PATTERN = re.compile(r"^Repris(?:e)? de (.+)$", re.MULTILINE)
SHA_PATTERN = re.compile(r"\b[0-9a-f]{7,40}\b")


def branch_names(git: Git, remote: str) -> list[str]:
    listing = git.run(
        "for-each-ref", "--format=%(refname:lstrip=3) %(symref)", f"refs/remotes/{remote}"
    )
    lines = (line.split() for line in listing.splitlines())
    return [words[0] for words in lines if len(words) == 1]


def cited_shas(git: Git, base: str) -> set[str]:
    """Les commits que notre histoire dit avoir repris."""
    messages = git.run("log", "--format=%B", base)
    lines = TAKEN_OVER_PATTERN.findall(messages)
    return {sha for line in lines for sha in SHA_PATTERN.findall(line)}


def absent_commits(git: Git, base: str, branch: str) -> list[list[str]]:
    log = git.run("log", "--format=%H%x1f%h%x1f%cs%x1f%P%x1f%s", f"{base}..{branch}")
    return [line.split("\x1f", 4) for line in log.splitlines()]


def analyse_commits(git: Git, base: str, branch: str, cited: set[str], name: str) -> BranchReport:
    head = git.run("log", "-1", "--format=%H%x1f%an%x1f%cs", branch).strip()
    sha, author, date = head.split("\x1f")
    commits = absent_commits(git, base, branch)
    report = BranchReport(name, sha, author, date, absent_count=len(commits))
    for full_sha, short_sha, commit_date, parents, subject in commits:
        if len(parents.split()) > 1:
            continue
        if any(full_sha.startswith(prefix) for prefix in cited):
            report.cited_count += 1
        else:
            report.missing_commits.append((short_sha, commit_date, subject))
    return report


def analyse_content(git: Git, base: str, branch: str, report: BranchReport) -> None:
    """Complète le rapport d'une branche dont des commits restent à reprendre."""
    fork_point = git.run("merge-base", base, branch).strip()
    tree, conflicts = git.merge(base, branch)
    changes = git.fields("diff", "--no-renames", "--name-only", "-z", base, tree)
    if not changes and not conflicts:
        report.missing_commits = []
        return
    report.conflicts = conflicts
    report.merge_changes = changes
    touched = git.fields("diff", "--no-renames", "--name-only", "-z", fork_point, branch)
    report.moved_files = moved_files(git, fork_point, base, touched)
    added = git.fields(
        "diff", "--no-renames", "--diff-filter=A", "--name-only", "-z", fork_point, branch
    )
    report.taken_migrations = taken_numbers(git, branch, base, added)


def analyse_branch(git: Git, base: str, remote: str, name: str, cited: set[str]) -> BranchReport:
    branch = f"refs/remotes/{remote}/{name}"
    report = analyse_commits(git, base, branch, cited, name)
    if report.missing_commits:
        try:
            analyse_content(git, base, branch, report)
        except RuntimeError as failure:
            # Une branche sans histoire commune ne doit pas cacher les autres.
            report.error = str(failure)
    return report
