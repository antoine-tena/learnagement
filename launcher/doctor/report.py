"""Lance tous les contrôles et écrit ce qu'ils ont trouvé."""

import contextlib
import sys
from collections.abc import Callable

from launcher.doctor.containers import check_containers
from launcher.doctor.context import DoctorContext
from launcher.doctor.engine import check_compose, check_engine, check_uv
from launcher.doctor.envfile import check_env_complete, check_env_present
from launcher.doctor.finding import Finding, Level
from launcher.doctor.ports import check_ports
from launcher.doctor.resources import check_disk, check_memory
from launcher.doctor.secrets_age import check_interrupted_rotation, check_secrets_age
from launcher.doctor.stale import check_env_copies, check_env_outdated

CHECKS: tuple[Callable[[DoctorContext], list[Finding]], ...] = (
    check_uv,
    check_engine,
    check_compose,
    check_memory,
    check_disk,
    check_env_present,
    check_env_complete,
    check_env_outdated,
    check_env_copies,
    check_interrupted_rotation,
    check_secrets_age,
    check_ports,
    check_containers,
)


def _run_check(check: Callable, context: DoctorContext) -> list[Finding]:
    """Un contrôle qui plante le dit, sans empêcher les autres."""
    try:
        return check(context)
    except Exception as error:  # le type seul : le message pourrait citer une valeur du .env
        name = check.__name__
        message = f"Le contrôle {name} n'a pas pu se faire ({type(error).__name__})."
        return [Finding(Level.WARNING, message)]


def diagnose(context: DoctorContext) -> list[Finding]:
    return [finding for check in CHECKS for finding in _run_check(check, context)]


def render(findings: list[Finding]) -> str:
    lines = []
    for finding in findings:
        lines.append(f"[{finding.level}] {finding.message}")
        lines.extend(f"    | {detail}" for detail in finding.details)
        if finding.fix:
            lines.append(f"    -> {finding.fix}")
    blocking = sum(finding.level is Level.BLOCKING for finding in findings)
    warnings = sum(finding.level is Level.WARNING for finding in findings)
    lines.append(f"{blocking} problème(s) bloquant(s), {warnings} avertissement(s).")
    return "\n".join(lines)


def run_doctor(context: DoctorContext | None = None) -> int:
    # Une console Windows en cp1252 ne doit pas faire planter le diagnostic sur un caractère
    with contextlib.suppress(AttributeError, ValueError):
        sys.stdout.reconfigure(errors="replace")
    findings = diagnose(context or DoctorContext())
    print(render(findings))
    return int(any(finding.level is Level.BLOCKING for finding in findings))
