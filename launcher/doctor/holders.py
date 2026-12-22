"""Qui tient un port : un conteneur du moteur, ou un programme de la machine."""

import re

from launcher.doctor.context import DoctorContext

# « 0.0.0.0:40080->80/tcp » de `ps --format {{.Ports}}`, podman comme docker
_PUBLISHED = re.compile(r":(\d+)->")
_SS_PROCESS = re.compile(r'\("([^"]+)",pid=(\d+)')


def parse_published_ports(output: str) -> dict[int, str]:
    """Le conteneur de chaque port publié, depuis des lignes `nom|ports`."""
    holder_by_port: dict[int, str] = {}
    for line in output.splitlines():
        name, _, ports = line.partition("|")
        for port in _PUBLISHED.findall(ports):
            holder_by_port[int(port)] = name
    return holder_by_port


def published_ports(context: DoctorContext) -> dict[int, str]:
    if not context.engine_answers:
        return {}
    command = context.engine_command
    answer = context.run([*command, "ps", "--format", "{{.Names}}|{{.Ports}}"])
    return parse_published_ports(answer.stdout) if answer.is_success else {}


def parse_ss(output: str) -> tuple[str, str] | None:
    """Le nom et le PID d'après `ss -ltnp` (Linux)."""
    match = _SS_PROCESS.search(output)
    return (match[1], match[2]) if match else None


def parse_lsof(output: str) -> tuple[str, str] | None:
    """Le nom et le PID d'après `lsof -nP -iTCP:<port> -sTCP:LISTEN` (macOS)."""
    for line in output.splitlines()[1:]:
        columns = line.split()
        if len(columns) > 1 and columns[1].isdigit():
            return columns[0], columns[1]
    return None


def parse_netstat(output: str, port: int) -> str | None:
    """Le PID en écoute sur `port` d'après `netstat -ano -p TCP` (Windows)."""
    for line in output.splitlines():
        columns = line.split()
        is_listening = len(columns) == 5 and columns[2].endswith(":0")
        if is_listening and columns[1].rsplit(":", 1)[-1] == str(port):
            return columns[4]
    return None


def _windows_process(context: DoctorContext, port: int) -> tuple[str, str] | None:
    pid = parse_netstat(context.run(["netstat", "-ano", "-p", "TCP"]).stdout, port)
    if not pid:
        return None
    listed = context.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"]).stdout
    name = listed.strip().split(",")[0].strip('"') if listed.startswith('"') else "inconnu"
    return name, pid


def process_on_port(context: DoctorContext, port: int) -> tuple[str, str] | None:
    """Le programme (nom seul : ses arguments peuvent contenir un secret) et son PID."""
    if context.platform == "win32":
        return _windows_process(context, port)
    if context.platform == "darwin":
        answer = context.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN"])
        return parse_lsof(answer.stdout)
    return parse_ss(context.run(["ss", "-ltnpH", f"sport = :{port}"]).stdout)
