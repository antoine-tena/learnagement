#!/usr/bin/env python3
"""Ce que font les branches des étudiants sur upstream (docs/git.md).

    python3 .github/scripts/student_branches.py [--all] [--full] [--no-fetch]
    python3 .github/scripts/student_branches.py --mark feature/x --decision "écartée : …"

Ne fait que lire chez upstream : ni branche, ni commentaire, ni issue. `--mark` écrit le seul
fichier de suivi, .github/student-branches.toml, à commiter.
"""

import argparse
import sys
from pathlib import Path

from student_branches_analysis import analyse_branch, branch_names, cited_shas
from student_branches_git import Git
from student_branches_render import render
from student_branches_tracking import mark_branch, read_tracking

TRACKING_PATH = ".github/student-branches.toml"


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Les branches d'upstream face à notre develop.")
    parser.add_argument("--base", default="origin/develop", help="notre branche d'intégration")
    parser.add_argument("--remote", default="upstream", help="le remote des étudiants")
    parser.add_argument("--all", action="store_true", help="montrer aussi les branches traitées")
    parser.add_argument("--full", action="store_true", help="ne pas couper les listes")
    parser.add_argument("--no-fetch", action="store_true", help="lire sans rien récupérer")
    parser.add_argument("--mark", metavar="BRANCHE", help="noter une branche comme traitée")
    parser.add_argument("--decision", default="", help="la décision prise, avec --mark")
    return parser.parse_args(arguments)


def fetch(git: Git, remote: str, base: str) -> None:
    git.run("fetch", "--quiet", "--prune", remote)
    base_remote, _, base_branch = base.partition("/")
    if base_branch and base_remote in git.run("remote").split():
        git.run("fetch", "--quiet", base_remote, base_branch)


def run(options: argparse.Namespace) -> str:
    git = Git(Path(Git(Path.cwd()).run("rev-parse", "--show-toplevel").strip()))
    tracking_path = git.repository / TRACKING_PATH
    # Sans récupération avec --mark : la branche est notée au commit qui a été examiné.
    if not options.no_fetch and not options.mark:
        fetch(git, options.remote, options.base)
    if options.mark:
        ref = f"refs/remotes/{options.remote}/{options.mark}"
        sha = git.run("rev-parse", "--verify", ref).strip()
        mark_branch(tracking_path, options.mark, sha, options.decision)
        return f"{options.mark} notée traitée à {sha[:8]} dans {TRACKING_PATH} (à commiter)."
    tracking = read_tracking(tracking_path)
    cited = cited_shas(git, options.base)
    reports = [
        analyse_branch(git, options.base, options.remote, name, cited)
        for name in branch_names(git, options.remote)
    ]
    if not reports:
        raise RuntimeError(f"Aucune branche du remote `{options.remote}` (git remote add …).")
    return render(reports, tracking, options.base, options.all, options.full)


def main(arguments: list[str]) -> int:
    try:
        print(run(parse_arguments(arguments)))
    except (RuntimeError, ValueError) as failure:
        print(failure, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
