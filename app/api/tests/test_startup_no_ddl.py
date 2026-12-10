import runpy
from pathlib import Path
from unittest.mock import patch

APP_FILE = Path(__file__).parents[1] / "app.py"


def test_api_startup_does_not_connect_to_mysql_or_execute_ddl() -> None:
    """Le démarrage de l'API (python app.py) ne doit exécuter aucun DDL ni init.init()."""
    with (
        patch(
            "mysql.connector.connect",
            side_effect=AssertionError("API startup must not connect to MySQL or execute DDL"),
        ),
        patch("uvicorn.run") as serve,
    ):
        runpy.run_path(str(APP_FILE), run_name="__main__")

    serve.assert_called_once()
