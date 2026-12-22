"""Les comptes MySQL, changés en une seule instruction : tous ou aucun."""

from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError
from launcher.rotation.execute import exec_in
from launcher.rotation.steps import Step

ROOT_LOGIN = "root"
ROOT_KEY = "MYSQL_ROOT_PASSWORD"
_ACCOUNT_KEYS = (
    ("MYSQL_USER_LOGIN", "MYSQL_USER_PASSWORD"),
    ("MYSQL_API_USER_LOGIN", "MYSQL_API_USER_PASSWORD"),
)


def _quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def _client(
    context: RotationContext, login: str, password: str, sql: str, database: str = ""
) -> str:
    command = ["mysql", "-h", "127.0.0.1", "--default-character-set=utf8mb4", "-u", login]
    command += ["-N", "-B", *([database] if database else [])]
    environment = {"MYSQL_PWD": password}
    return exec_in(context, context.old["MYSQL_SERVER"], command, env=environment, stdin=sql)


def _opens(context: RotationContext, login: str, password: str) -> bool:
    try:
        _client(context, login, password, "SELECT 1;")
    except RotationError:
        return False
    return True


def root_password(context: RotationContext) -> str:
    """L'ancien ou le nouveau, selon l'endroit où l'on en est."""
    for password in context.candidates(ROOT_KEY):
        if _opens(context, ROOT_LOGIN, password):
            return password
    raise RotationError("MYSQL_ROOT_PASSWORD du .env n'ouvre pas la base : rien n'est changé.")


def query(context: RotationContext, sql: str) -> str:
    """Du SQL en root dans la base de l'instance."""
    password = root_password(context)
    return _client(context, ROOT_LOGIN, password, sql, context.old["MYSQL_DB"])


def _logins(context: RotationContext) -> dict[str, str]:
    """Chaque compte à changer et la variable de son mot de passe."""
    logins = {ROOT_LOGIN: ROOT_KEY} if ROOT_KEY in context.new else {}
    for login_key, password_key in _ACCOUNT_KEYS:
        if password_key in context.new and context.old.get(login_key):
            logins[context.old[login_key]] = password_key
    return logins


def _accounts(context: RotationContext) -> list[tuple[str, str]]:
    """Les comptes (nom, hôte) qui existent dans la base."""
    names = ", ".join(_quote(login) for login in _logins(context))
    rows = query(context, f"SELECT user, host FROM mysql.user WHERE user IN ({names});")
    return [tuple(line.split("\t")) for line in rows.splitlines() if line]


def set_passwords(context: RotationContext, is_new: bool) -> None:
    logins = _logins(context)
    changes = ", ".join(
        f"{_quote(user)}@{_quote(host)} IDENTIFIED BY "
        f"{_quote(context.target(logins[user], is_new))}"
        for user, host in _accounts(context)
    )
    query(context, f"ALTER USER {changes};")


def _require_logins(context: RotationContext, is_new: bool) -> None:
    existing = {user for user, _ in _accounts(context)}
    for login, key in _logins(context).items():
        if login in existing and not _opens(context, login, context.target(key, is_new)):
            which = "Le nouveau" if is_new else "L'ancien"
            raise RotationError(f"{which} mot de passe de {key} n'ouvre pas la base.")


def mysql_step(context: RotationContext) -> Step:
    return Step(
        "comptes MySQL",
        apply=lambda: set_passwords(context, is_new=True),
        revert=lambda: set_passwords(context, is_new=False),
        check=lambda: _require_logins(context, is_new=False),
        verify=lambda: _require_logins(context, is_new=True),
    )
