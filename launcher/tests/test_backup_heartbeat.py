"""Le battement de la sauvegarde : envoyé tant qu'elle est saine, plus du tout après un échec.

Un moniteur « Heartbeat » alerte sur le silence : l'appeler à l'échec (BACKUP_ALERT_URL) dirait
au contraire que tout va bien.
"""

import http.server
import subprocess
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

from launcher import compose
from launcher.config import CONTAINERS
from launcher.tests.conftest import ROOT, compose_variables

BACKUP_SCRIPT = ROOT / "deploy" / "backup" / "backup.sh"
UNREACHABLE_URL = "http://127.0.0.1:1/heartbeat"


class _PingHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.server.paths.append(self.path)  # type: ignore[attr-defined]
        self.send_response(200)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


@pytest.fixture
def ping_server() -> Iterator[tuple[str, list[str]]]:
    server = http.server.HTTPServer(("127.0.0.1", 0), _PingHandler)
    server.paths = []  # type: ignore[attr-defined]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/heartbeat/abc", server.paths  # type: ignore[attr-defined]
    server.shutdown()
    server.server_close()


def _health(state: Path, heartbeat_url: str, backup: str = "true") -> int:
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "BACKUP": backup,
        "STATE_DIRECTORY": str(state),
        "BACKUP_HEARTBEAT_URL": heartbeat_url,
    }
    return subprocess.run(["bash", str(BACKUP_SCRIPT), "health"], env=env).returncode


def test_healthy_backup_sends_the_heartbeat(
    tmp_path: Path, ping_server: tuple[str, list[str]]
) -> None:
    url, pings = ping_server
    (tmp_path / "last_success").write_text(str(int(time.time())), encoding="utf-8")
    assert _health(tmp_path, url) == 0
    assert pings == ["/heartbeat/abc"]


def test_failed_backup_sends_no_heartbeat(
    tmp_path: Path, ping_server: tuple[str, list[str]]
) -> None:
    url, pings = ping_server
    (tmp_path / "last_success").write_text(str(int(time.time())), encoding="utf-8")
    (tmp_path / "last_error").write_text("1 sauvegarde ratée", encoding="utf-8")
    assert _health(tmp_path, url) != 0
    assert pings == []


def test_stale_backup_sends_no_heartbeat(
    tmp_path: Path, ping_server: tuple[str, list[str]]
) -> None:
    url, pings = ping_server
    (tmp_path / "last_success").write_text("0", encoding="utf-8")
    assert _health(tmp_path, url) != 0
    assert pings == []


def test_disabled_backup_sends_no_heartbeat(
    tmp_path: Path, ping_server: tuple[str, list[str]]
) -> None:
    url, pings = ping_server
    assert _health(tmp_path, url, backup="false") == 0
    assert pings == []


def test_unreachable_monitoring_leaves_the_backup_healthy(tmp_path: Path) -> None:
    (tmp_path / "last_success").write_text(str(int(time.time())), encoding="utf-8")
    assert _health(tmp_path, UNREACHABLE_URL) == 0


def test_the_backup_container_receives_the_heartbeat_address() -> None:
    variables = compose_variables(ENV="prod", INSTANCE_PROTOCOL="https")
    services = yaml.safe_load(compose.render_compose(CONTAINERS["prod"], variables))["services"]
    environment = services["data_mysql_backup_test"]["environment"]
    assert environment["BACKUP_HEARTBEAT_URL"] == "${BACKUP_HEARTBEAT_URL:-}"


def test_launcher_learns_the_backup_health_before_it_gives_up() -> None:
    """[REGRESSION-TEST] T-79 : podman ne sonde qu'après `interval` ; à 10 minutes, le lanceur,
    qui attend 5 minutes, abandonnait le démarrage de la production.
    """
    variables = compose_variables(ENV="prod", INSTANCE_PROTOCOL="https")
    services = yaml.safe_load(compose.render_compose(CONTAINERS["prod"], variables))["services"]
    for name, service in services.items():
        interval = str(service.get("healthcheck", {}).get("interval", "0s"))
        seconds = int(interval[:-1]) * {"s": 1, "m": 60, "h": 3600}[interval[-1]]
        assert seconds < compose.READY_TIMEOUT_SECONDS, name
