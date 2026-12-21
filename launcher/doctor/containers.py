"""Les conteneurs de l'instance en échec, avec leurs dernières lignes de journal, masquées."""

import os
import re
from dataclasses import dataclass

from launcher.doctor.context import DoctorContext
from launcher.doctor.envfile import LAUNCH
from launcher.doctor.finding import Finding, Level
from launcher.env_propagation import parse_dotenv
from launcher.masking import mask, sensitive_values

LOG_TAIL_LINES = 15
LOG_LINE_MAX_LENGTH = 300
_EXIT_CODE = re.compile(r"Exited \((\d+)\)")
# 0 : fini ou arrêté ; 143 : arrêté à la demande (SIGTERM)
STOPPED_EXIT_CODES = (0, 143)


@dataclass(frozen=True)
class Container:
    name: str
    state: str
    status: str


def parse_containers(output: str) -> list[Container]:
    rows = (line.split("|", 2) for line in output.splitlines())
    return [Container(*row) for row in rows if len(row) == 3]


def failure_of(container: Container) -> str:
    """Pourquoi ce conteneur est en échec, vide s'il ne l'est pas."""
    if "(unhealthy)" in container.status:
        return "sa sonde de santé échoue"
    state = container.state.lower()
    if state in ("restarting", "dead"):
        return "il redémarre en boucle" if state == "restarting" else "il est mort"
    if state in ("created", "configured", "initialized"):
        return "il n'a jamais démarré (port pris, image ou dépendance en échec)"
    match = _EXIT_CODE.search(container.status)
    if state == "exited" and match and int(match[1]) not in STOPPED_EXIT_CODES:
        return f"il s'est arrêté avec le code {match[1]}"
    return ""


def instance_containers(context: DoctorContext) -> list[Container]:
    if not context.engine_answers:
        return []
    command = context.engine_command
    listing = [*command, "ps", "-a", "--format", "{{.Names}}|{{.State}}|{{.Status}}"]
    answer = context.run(listing)
    if not answer.is_success:
        return []
    suffix = f"_{context.instance_name}"
    return [
        container
        for container in parse_containers(answer.stdout)
        if container.name.endswith(suffix)
        and container.name.startswith(("learnagement_", "socket_proxy_"))
    ]


def secret_values(context: DoctorContext) -> set[str]:
    """Les secrets connus sur le disque et dans le shell, pour les masquer partout."""
    environments = [dict(os.environ)]
    for path in context.root.glob(".env*"):
        if path.is_file():
            environments.append(parse_dotenv(path))
    return sensitive_values(*environments)


def log_tail(context: DoctorContext, name: str) -> tuple[str, ...]:
    """Les dernières lignes du journal : masquées en entier, puis seulement raccourcies."""
    tail = ["logs", "--tail", str(LOG_TAIL_LINES), name]
    answer = context.run([*context.engine_command, *tail])
    text = mask(f"{answer.stdout}\n{answer.stderr}", secret_values(context))
    lines = [line for line in text.splitlines() if line.strip()]
    return tuple(line[:LOG_LINE_MAX_LENGTH] for line in lines[-LOG_TAIL_LINES:])


def check_containers(context: DoctorContext) -> list[Finding]:
    engine = context.engine_command
    findings = []
    for container in instance_containers(context):
        reason = failure_of(container)
        if not reason:
            continue
        message = f"Le conteneur « {container.name} » est en échec : {reason}."
        fix = f"{engine[0]} logs {container.name}  puis  {LAUNCH} stop && {LAUNCH} start"
        details = log_tail(context, container.name)
        findings.append(Finding(Level.BLOCKING, message, fix, details))
    return findings
