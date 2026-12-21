"""Les services d'une instance de production simulés : chacun n'ouvre qu'au bon mot de passe."""

import json
import re
import subprocess

from launcher.rotation.administrator import password_hash

_QUOTED = r"'((?:[^'\\]|\\.|'')*)'"
_ALTER_USER = re.compile(rf"{_QUOTED}@{_QUOTED} IDENTIFIED BY {_QUOTED}")
_ALTER_ROLE = re.compile(rf'ALTER ROLE "(\w+)" WITH PASSWORD {_QUOTED};')


class RefusedError(Exception):
    pass


class FakeServices:
    """`run` remplace `subprocess.run` ; `failing` fait tomber la commande qui le contient."""

    def __init__(self, env: dict[str, str]) -> None:
        self.mysql = {
            "root": env["MYSQL_ROOT_PASSWORD"],
            env["MYSQL_USER_LOGIN"]: env["MYSQL_USER_PASSWORD"],
            env["MYSQL_API_USER_LOGIN"]: env["MYSQL_API_USER_PASSWORD"],
        }
        self.admin_hash = password_hash.hash(env["LEARNAGEMENT_ADMINISTRATOR_PASSWORD"])
        self.glitchtip = env["GLITCHTIP_DB_PASSWORD"]
        self.keycloak_admin = env["KEYCLOAK_ADMIN_PASSWORD"]
        self.keycloak_client = "secret-keycloak-generated-at-import"
        self.restic_keys = {"old-key": env["BACKUP_PASSWORD"]}
        self.running: list[str] = []
        self.argv: list[list[str]] = []
        self.failing: list[str] = []

    def state(self) -> tuple:
        return (
            dict(self.mysql),
            self.admin_hash,
            self.glitchtip,
            self.keycloak_admin,
            self.keycloak_client,
            sorted(self.restic_keys.values()),
        )

    def run(self, command: list[str], **options: object) -> subprocess.CompletedProcess:
        self.argv.append(command)
        stdin, env = str(options.get("input") or ""), options.get("env") or {}
        line = " ".join(command)
        try:
            for marker in self.failing:
                if marker in f"{line} {stdin}":
                    self.failing.remove(marker)
                    raise RefusedError(f"panne provoquée, {stdin}")
            output = self._answer(command, stdin, env)
        except RefusedError as error:
            return subprocess.CompletedProcess(command, 1, "", str(error))
        return subprocess.CompletedProcess(command, 0, output, "")

    def _answer(self, command: list[str], stdin: str, env: dict) -> str:
        if command[1] == "ps":
            return "\n".join(self.running)
        for word, service in (("mysql", self._mysql), ("psql", self._psql)):
            if word in command:
                return service(command, stdin, env)
        if "keys" in command:
            return self._restic(command[command.index("keys") + 1 :], stdin)
        return self._keycloak(command, stdin, env)

    def _mysql(self, command: list[str], stdin: str, env: dict) -> str:
        login = command[command.index("-u") + 1]
        if self.mysql.get(login) != env["MYSQL_PWD"]:
            raise RefusedError(f"Access denied for user '{login}'")
        if stdin.startswith("SELECT user, host"):
            return "".join(f"{user}\t%\n" for user in self.mysql if f"'{user}'" in stdin)
        if stdin.startswith("ALTER USER"):
            self.mysql.update({user: password for user, _, password in _ALTER_USER.findall(stdin)})
        if stdin.startswith("SELECT password"):
            return f"{self.admin_hash}\n"
        if stdin.startswith("UPDATE LNM_administratif"):
            self.admin_hash = stdin.split("password='")[1].split("'")[0]
        return ""

    def _psql(self, command: list[str], stdin: str, env: dict) -> str:
        if "-h" in command and env["PGPASSWORD"] != self.glitchtip:
            raise RefusedError("password authentication failed")
        if "pg_roles" in stdin:
            return "glitchtip\n"
        for _, password in _ALTER_ROLE.findall(stdin):
            self.glitchtip = password
        return ""

    def _restic(self, action: list[str], stdin: str) -> str:
        old, new = stdin.split()
        opened = self.restic_keys.values()
        if action[0] == "check" and old not in opened:
            raise RefusedError("wrong password")
        if action[0] == "add" and new not in opened:
            self.restic_keys["new-key"] = new
        if action[0] == "current" and new in opened:
            return json.dumps([{"id": "old-key"}, {"id": "new-key", "current": True}])
        if action[0] == "remove":
            del self.restic_keys[action[1]]
        if action[0] == "verify" and not {old, new} <= set(opened):
            raise RefusedError("wrong password")
        return ""

    def _keycloak(self, command: list[str], stdin: str, env: dict) -> str:
        if "credentials" in command:
            if env["KC_CLI_PASSWORD"] != self.keycloak_admin:
                raise RefusedError("Invalid user credentials")
        elif "clients" in command:
            return json.dumps([{"id": "client-id"}])
        elif "clients/client-id/client-secret" in command:
            return json.dumps({"type": "secret", "value": self.keycloak_client})
        elif "clients/client-id" in command:
            self.keycloak_client = json.loads(stdin)["secret"]
        elif "users" in command:
            return json.dumps([{"id": "user-id"}])
        elif "users/user-id/reset-password" in command:
            self.keycloak_admin = json.loads(stdin)["value"]
        return ""


THIRD_PARTY = {"LLM_API_KEY": "llm-key-from-the-school", "GOOGLE_MAPS_API_KEY": "maps-key-123456"}
