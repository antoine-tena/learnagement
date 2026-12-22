"""Les outils : uv, le moteur de conteneurs et sa compose."""

import importlib.util

from launcher.doctor import UV_INSTALL_URL
from launcher.doctor.context import DoctorContext
from launcher.doctor.finding import Finding, Level

_LINUX_PACKAGES = "sudo apt install podman podman-compose"
_INSTALL_ENGINE = {
    "darwin": "brew install podman podman-compose && podman machine init && podman machine start",
    "win32": "winget install RedHat.Podman ; podman machine init ; podman machine start",
}
_INSTALL_COMPOSE = {
    "darwin": "brew install podman-compose",
    "win32": "uv tool install podman-compose",
}
_UV_INSTALL = {"win32": 'powershell -c "irm https://astral.sh/uv/install.ps1 | iex"'}
_UV_INSTALL_UNIX = "curl -LsSf https://astral.sh/uv/install.sh | sh"
LAUNCHER_MODULES = ("click", "dotenv", "cryptography", "pwdlib", "bcrypt")


def _has_launcher_modules() -> bool:
    return all(importlib.util.find_spec(module) for module in LAUNCHER_MODULES)


def check_uv(context: DoctorContext) -> list[Finding]:
    if context.which("uv"):
        return [Finding(Level.OK, "uv est installé.")]
    if _has_launcher_modules():
        return [Finding(Level.OK, "Les dépendances du lanceur sont là (sans uv).")]
    command = _UV_INSTALL.get(context.platform, _UV_INSTALL_UNIX)
    message = f"uv n'est pas installé : le lanceur ne peut pas démarrer ({UV_INSTALL_URL})."
    return [Finding(Level.BLOCKING, message, command)]


def _restart_command(context: DoctorContext, stderr: str) -> str:
    """La commande qui remet le moteur en marche, selon le système et l'erreur."""
    if context.platform in ("darwin", "win32"):
        if context.is_podman:
            return "podman machine start  (la première fois : podman machine init)"
        if context.platform == "darwin":
            return "open -a Docker"
        return 'start "" "C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe"'
    if context.is_podman:
        return "podman system migrate && podman info"
    if "permission denied" in stderr.lower():
        return "sudo usermod -aG docker $USER  (puis fermer et rouvrir la session)"
    return "sudo systemctl start docker"


def check_engine(context: DoctorContext) -> list[Finding]:
    command = context.engine_command
    if not command:
        install = _INSTALL_ENGINE.get(context.platform, _LINUX_PACKAGES)
        message = "Aucun moteur de conteneurs : ni podman ni docker n'est installé."
        return [Finding(Level.BLOCKING, message, install)]
    answer = context.run([*command, "info"])
    if answer.is_success:
        return [Finding(Level.OK, f"Le moteur de conteneurs ({command[0]}) répond.")]
    message = f"Le moteur de conteneurs ({command[0]}) est installé mais ne répond pas."
    return [Finding(Level.BLOCKING, message, _restart_command(context, answer.stderr))]


def _compose_command(context: DoctorContext) -> list[str]:
    configured = context.settings.get("DOCKER_COMPOSE_COMMAND", "").strip()
    if configured and configured != "auto":
        return configured.split()
    return [*context.engine_command, "compose"]


def check_compose(context: DoctorContext) -> list[Finding]:
    if not context.engine_command:
        return []
    command = _compose_command(context)
    if context.run([*command, "version"]).is_success:
        return [Finding(Level.OK, f"La compose ({' '.join(command)}) répond.")]
    install = _INSTALL_COMPOSE.get(context.platform, "sudo apt install podman-compose")
    if not context.is_podman:
        install = "sudo apt install docker-compose-plugin" if context.platform == "linux" else ""
        install = install or "Mettre à jour Docker Desktop, qui contient la compose"
    message = f"La compose ({' '.join(command)}) ne répond pas."
    return [Finding(Level.BLOCKING, message, install)]
