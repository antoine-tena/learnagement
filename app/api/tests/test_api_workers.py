"""Tests de la configuration des travailleurs uvicorn (`API_WORKERS`)."""

from __future__ import annotations

import runpy
from pathlib import Path
from unittest.mock import patch

import pytest

from app import _parse_workers

APP_FILE = Path(__file__).parents[1] / "app.py"


def test_parse_workers_defaults_and_clamps() -> None:
    assert _parse_workers(None) == 1
    assert _parse_workers("") == 1
    assert _parse_workers("invalid") == 1
    assert _parse_workers("0") == 1
    assert _parse_workers("-2") == 1
    assert _parse_workers("4") == 4


def test_startup_uses_import_string_when_multiple_workers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("API_WORKERS", "3")
    with patch("uvicorn.run") as serve:
        runpy.run_path(str(APP_FILE), run_name="__main__")

    serve.assert_called_once()
    assert serve.call_args.args[0] == "app:app"
    assert serve.call_args.kwargs["workers"] == 3


def test_startup_leaves_a_loaded_machine_time_to_start_workers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """[REGRESSION-TEST] T-79 : au-delà de 5 s d'import, uvicorn tuait ses travailleurs sans fin."""
    monkeypatch.setenv("API_WORKERS", "2")
    with patch("uvicorn.run") as serve:
        runpy.run_path(str(APP_FILE), run_name="__main__")

    assert serve.call_args.kwargs["timeout_worker_healthcheck"] >= 120
