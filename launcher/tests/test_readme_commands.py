"""Chaque commande du lanceur citée par ces pages existe, avec ses options, et répond à --help."""

import re
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from launcher.cli import cli

ROOT = Path(__file__).resolve().parents[2]
PAGES = ("README.md", "docs/runbook.md", "docs/prod.md")
FENCE_PATTERN = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```", re.DOTALL | re.MULTILINE)
# comme Markdown : une citation se ferme par autant d'accents graves qu'elle en a ouvert
SPAN_PATTERN = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
COMMAND_PATTERN = re.compile(r"(?:Learnagement|bootstrap)\.py([^\n#&|;]*)")


def cited_commands() -> list[str]:
    """Ce qui suit `Learnagement.py` ou `bootstrap.py` dans le code des pages."""
    text = "\n".join((ROOT / page).read_text(encoding="utf-8") for page in PAGES)
    spans = SPAN_PATTERN.findall(FENCE_PATTERN.sub("", text))
    # une citation en ligne peut passer à la ligne
    code = "\n".join(
        [*FENCE_PATTERN.findall(text), *(" ".join(span.split()) for _ticks, span in spans)]
    )
    return sorted({arguments.strip() for arguments in COMMAND_PATTERN.findall(code)})


def resolve(arguments: str) -> tuple[list[str], list[str]]:
    """Le chemin de la commande (`lab new`) et ses options ; lève si l'un des deux n'existe pas."""
    command: click.Command = cli
    path: list[str] = []
    words = arguments.replace("[", " ").replace("]", " ").split()
    while words and isinstance(command, click.Group) and not words[0].startswith(("-", "<")):
        assert words[0] in command.commands, f"commande inconnue : {words[0]}"
        command = command.commands[words[0]]
        path.append(words.pop(0))
    options = [word.partition("=")[0] for word in words if word.startswith("-")]
    known = {name for parameter in command.params for name in parameter.opts} | {"--help"}
    assert set(options) <= known, f"option inconnue de `{' '.join(path)}` : {options}"
    return path, options


def test_the_readme_cites_commands() -> None:
    commands = " ".join(cited_commands())
    for name in ("start", "stop", "backupdb", "structuredb", "purge-personal-data", "lab promote"):
        assert name in commands


@pytest.mark.parametrize("arguments", cited_commands())
def test_cited_command_answers_help(arguments: str) -> None:
    path, _options = resolve(arguments)
    answer = CliRunner().invoke(cli, [*path, "--help"])
    assert answer.exit_code == 0, answer.output
    assert "Usage:" in answer.output


@pytest.mark.parametrize("arguments", ["-stop", "stopp", "start --from-zero"])
def test_wrong_command_is_refused(arguments: str) -> None:
    with pytest.raises(AssertionError):
        resolve(arguments)
