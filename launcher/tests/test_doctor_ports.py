"""T-116 : les ports pris, et par quoi ; la table des ports suit les fragments compose."""

import re
import socket
from pathlib import Path

import pytest

from launcher import compose
from launcher.config import CONTAINERS
from launcher.doctor.finding import Level
from launcher.doctor.holders import parse_lsof, parse_netstat, parse_published_ports, parse_ss
from launcher.doctor.ports import check_ports, needed_ports
from launcher.doctor.probe import PORT_BUSY, PORT_FREE, probe_port
from launcher.tests.conftest import ROOT, Generator
from launcher.tests.doctor_fakes import FakeMachine

SS_LINE = 'LISTEN 0 511 0.0.0.0:40080 0.0.0.0:* users:(("nginx",pid=4242,fd=6))'
LSOF_OUTPUT = "COMMAND PID USER FD\nnginx 4242 me 6u IPv4 TCP *:40080 (LISTEN)\n"
NETSTAT_OUTPUT = "  TCP    0.0.0.0:40080    0.0.0.0:0    LISTENING    4242\n"
PUBLISHED_PORT = re.compile(r'^\s*- "?(?:127\.0\.0\.1:)?(\d+):\d+"?\s*$', re.MULTILINE)


@pytest.fixture
def machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeMachine:
    monkeypatch.delenv("DOCKER_COMMAND", raising=False)
    fake = FakeMachine(tmp_path)
    fake.write_env(ENV="dev", INSTANCE_NAME="dev", FRONT_PHP_PORT="40080")
    return fake


@pytest.mark.parametrize(
    ("platform", "command", "output", "stop"),
    [
        ("linux", "ss", SS_LINE, "kill 4242"),
        ("darwin", "lsof", LSOF_OUTPUT, "kill 4242"),
        ("win32", "netstat", NETSTAT_OUTPUT, "taskkill /PID 4242 /F"),
    ],
)
def test_taken_port_names_the_program_and_how_to_free_it(
    machine: FakeMachine, platform: str, command: str, output: str, stop: str
) -> None:
    machine.platform = platform
    machine.port_states = {40080: PORT_BUSY}
    machine.answer(command, stdout=output)
    machine.answer("tasklist", stdout='"nginx.exe","4242","Console","1","9 Ko"\n')
    [finding] = check_ports(machine.context)
    assert finding.level is Level.BLOCKING
    assert "40080 (FRONT_PHP_PORT)" in finding.message
    assert "nginx" in finding.message
    assert finding.fix.startswith(stop)


def test_port_of_another_container_gives_the_stop_command(machine: FakeMachine) -> None:
    machine.answer("podman ps --format", stdout="autre_web|0.0.0.0:40080->80/tcp\n")
    [finding] = check_ports(machine.context)
    assert "conteneur « autre_web »" in finding.message
    assert finding.fix.startswith("podman stop autre_web")


def test_port_of_the_instance_itself_is_no_problem(machine: FakeMachine) -> None:
    machine.answer("podman ps --format", stdout="learnagement_php_dev|0.0.0.0:40080->80/tcp\n")
    machine.port_states = {40080: PORT_BUSY}
    [finding] = check_ports(machine.context)
    assert finding.level is Level.OK


def test_parsers_ignore_other_lines() -> None:
    assert parse_ss("") is None
    assert parse_lsof("COMMAND PID\n") is None
    assert parse_netstat(NETSTAT_OUTPUT, 80) is None
    assert parse_published_ports("a|\nb|127.0.0.1:81->80/tcp, 443/tcp") == {81: "b"}


def test_probe_sees_a_listening_socket() -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert probe_port(port) == PORT_BUSY
    assert probe_port(port) == PORT_FREE


@pytest.mark.parametrize(
    ("env_name", "overrides"),
    [
        ("dev", {}),
        ("monitoring", {}),
        ("ia", {}),
        ("prod", {"TRAEFIK_MODE": "local"}),
        ("prod", {"TRAEFIK_MODE": "domain", "DOMAIN": "learn.example.org"}),
    ],
)
def test_needed_ports_are_the_ones_compose_publishes(
    generate: Generator,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    env_name: str,
    overrides: dict[str, str],
) -> None:
    variables = generate(env_name) | overrides
    machine = FakeMachine(tmp_path / "machine")
    machine.write_env(**variables)
    monkeypatch.chdir(ROOT)
    values = variables | {"USERNS_MODE": "host", "DOCKER_SOCKET_PATH": "/run/test.sock"}
    rendered = compose.render_compose(CONTAINERS[env_name], values, projects=[])
    published = {int(port) for port in PUBLISHED_PORT.findall(rendered)}
    assert set(needed_ports(machine.context)) == published


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_probe_connects_where_binding_would_not_see_the_listener(platform: str) -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        assert probe_port(server.getsockname()[1], platform) == PORT_BUSY
