"""Les lignes d'un fragment compose qui dépendent de l'instance, marquées `# si: <étiquettes>`.

```yaml
        ports: # si: !traefik
            - "${FRONT_PHP_PORT}:${FRONT_PHP_DOCKER_PORT}"
```

La ligne marquée, et tout ce qui est plus indenté en dessous, reste quand chaque étiquette est
active (`!étiquette` : quand elle ne l'est pas). Sinon elle disparaît. Un fragment non filtré
reste du YAML valide : le marqueur n'est qu'un commentaire.
"""

import re

MARKER = re.compile(r"\s+# si:(?P<conditions>.*)$")
NEGATION = "!"


def holds(conditions: str, tags: set[str]) -> bool:
    """Chaque étiquette de `conditions` est active (ou inactive, si elle porte un `!`)."""
    for condition in conditions.split():
        wanted = not condition.startswith(NEGATION)
        if (condition.removeprefix(NEGATION) in tags) is not wanted:
            return False
    return True


def indentation(line: str) -> int:
    return len(line) - len(line.lstrip())


def filter_lines(content: str, tags: set[str]) -> str:
    """Le fragment sans les lignes dont une condition est fausse, ni ce qu'elles contiennent."""
    kept: list[str] = []
    dropped_indent: int | None = None
    for line in content.splitlines():
        if dropped_indent is not None:
            if not line.strip() or indentation(line) > dropped_indent:
                continue
            dropped_indent = None
        marker = MARKER.search(line)
        if marker is None:
            kept.append(line)
        elif holds(marker["conditions"], tags):
            kept.append(line[: marker.start()])
        else:
            dropped_indent = indentation(line)
    return "\n".join(kept) + "\n"
