"""Tests de la mesure CPU et mémoire des conteneurs (`launcher.perf`)."""

from __future__ import annotations

import subprocess
from unittest.mock import patch

import pytest

from launcher import docker, perf


def test_parse_stats_output_filters_by_prefix() -> None:
    raw = (
        "learnagement_backend_python_prod\t2.50%\t128MiB / 512MiB\t25.00%\n"
        "other_container\t10.00%\t50MiB / 1GiB\t5.00%\n"
        "learnagement_data_mysql_prod\t1.10%\t256MiB / 1GiB\t25.00%\n"
    )
    stats = perf.parse_stats_output(raw)
    assert stats == [
        perf.ContainerStat(
            "learnagement_backend_python_prod", "2.50%", "128MiB / 512MiB", "25.00%"
        ),
        perf.ContainerStat("learnagement_data_mysql_prod", "1.10%", "256MiB / 1GiB", "25.00%"),
    ]


def test_parse_stats_output_all_containers_without_prefix() -> None:
    raw = "other_container\t10.00%\t50MiB / 1GiB\t5.00%\n"
    stats = perf.parse_stats_output(raw, prefix="")
    assert len(stats) == 1
    assert stats[0].name == "other_container"


def test_collect_container_stats_invokes_detected_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(docker, "docker_command", lambda: ["podman"])
    completed = subprocess.CompletedProcess(
        args=["podman", "stats", "--no-stream", "--format", perf.STATS_FORMAT],
        returncode=0,
        stdout="learnagement_web_prod\t0.42%\t64MiB / 256MiB\t25.00%\n",
    )
    with patch.object(perf.subprocess, "run", return_value=completed) as run_mock:
        stats = perf.collect_container_stats()

    run_mock.assert_called_once_with(
        ["podman", "stats", "--no-stream", "--format", perf.STATS_FORMAT],
        capture_output=True,
        text=True,
        check=True,
    )
    assert stats == [
        perf.ContainerStat("learnagement_web_prod", "0.42%", "64MiB / 256MiB", "25.00%")
    ]


def test_format_stats_table_renders_headers_and_empty_state() -> None:
    assert "Aucun conteneur" in perf.format_stats_table([])
    table = perf.format_stats_table(
        [perf.ContainerStat("learnagement_api", "1.5%", "90MiB / 512MiB", "17.5%")]
    )
    assert "Conteneur" in table
    assert "learnagement_api" in table
    assert "90MiB / 512MiB" in table


def test_main_returns_nonzero_when_engine_missing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def _missing() -> list[str]:
        raise docker.NoContainerEngineError("no engine")

    monkeypatch.setattr(docker, "docker_command", _missing)
    assert perf.main([]) == 1
    assert "no engine" in capsys.readouterr().err
