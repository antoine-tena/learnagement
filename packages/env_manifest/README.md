# env-manifest

Bibliothèque Python autonome permettant de décrire dans un manifeste TOML quelles variables
d'environnement appartiennent à quels conteneurs, de valider leurs valeurs aux frontières et de
générer l'environnement minimal de chaque conteneur.

Aucune dépendance externe à l'exécution (bibliothèque standard Python uniquement).

## Exemple de manifeste (`env.manifest.toml`)

```toml
version = 1

[containers]
names = ["web", "api", "db"]

[variables.ENV]
containers = ["web", "api"]
required = true
default = "dev"
type = "enum"
choices = ["dev", "prod"]

[variables.DB_ROOT_PASSWORD]
containers = ["db"]
secret = true
required = true
```

## Utilisation

```python
from pathlib import Path
from env_manifest import load_manifest, parse_dotenv, render_container_env, write_env_file

manifest = load_manifest(Path("env.manifest.toml"))
source = parse_dotenv(Path(".env"))
web_env = render_container_env(manifest, "web", source)
write_env_file(web_env, Path(".env.web"))
```

## Tests

```bash
uv run pytest
```
