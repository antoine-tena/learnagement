"""Mesure de la consommation CPU et mémoire des conteneurs (podman/docker stats)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass

from launcher import docker

STATS_FORMAT = "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"
DEFAULT_PREFIX = "learnagement_"


@dataclass(frozen=True)
class ContainerStat:
    """Mesure instantanée CPU et mémoire d'un conteneur."""

    name: str
    cpu_percent: str
    mem_usage: str
    mem_percent: str


def parse_stats_output(output: str, prefix: str = DEFAULT_PREFIX) -> list[ContainerStat]:
    """Analyse la sortie tabulée de `podman/docker stats --no-stream`."""
    stats: list[ContainerStat] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) != 4:
            continue
        name, cpu_percent, mem_usage, mem_percent = (part.strip() for part in parts)
        if prefix and not name.startswith(prefix):
            continue
        stats.append(
            ContainerStat(
                name=name,
                cpu_percent=cpu_percent,
                mem_usage=mem_usage,
                mem_percent=mem_percent,
            )
        )
    return stats


def collect_container_stats(prefix: str = DEFAULT_PREFIX) -> list[ContainerStat]:
    """Exécute `<moteur> stats --no-stream` et retourne les mesures filtrées."""
    cmd = [*docker.docker_command(), "stats", "--no-stream", "--format", STATS_FORMAT]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return parse_stats_output(result.stdout, prefix=prefix)


def format_stats_table(stats: list[ContainerStat]) -> str:
    """Met en forme les mesures en tableau lisible."""
    if not stats:
        return "Aucun conteneur actif trouvé."
    headers = ("Conteneur", "CPU", "Mémoire", "Mémoire %")
    rows = [(s.name, s.cpu_percent, s.mem_usage, s.mem_percent) for s in stats]
    widths = [
        max(len(headers[col]), *(len(row[col]) for row in rows)) for col in range(len(headers))
    ]
    lines = [
        "  ".join(headers[col].ljust(widths[col]) for col in range(len(headers))),
        "  ".join("-" * widths[col] for col in range(len(headers))),
    ]
    for row in rows:
        lines.append("  ".join(row[col].ljust(widths[col]) for col in range(len(headers))))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée CLI : `python -m launcher.perf`."""
    parser = argparse.ArgumentParser(
        description="Mesure la consommation CPU et mémoire des conteneurs Learnagement."
    )
    parser.add_argument(
        "--prefix",
        default=DEFAULT_PREFIX,
        help=f"Préfixe des noms de conteneurs à afficher (défaut : {DEFAULT_PREFIX})",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        dest="show_all",
        help="Affiche tous les conteneurs sans filtrer par préfixe",
    )
    args = parser.parse_args(argv)
    prefix = "" if args.show_all else args.prefix
    try:
        stats = collect_container_stats(prefix=prefix)
    except (docker.NoContainerEngineError, subprocess.CalledProcessError) as error:
        print(f"Erreur lors de la mesure des conteneurs : {error}", file=sys.stderr)
        return 1
    print(format_stats_table(stats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
