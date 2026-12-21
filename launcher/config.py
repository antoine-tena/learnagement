# Couleurs pour les messages (non directement nécessaires dans Python mais émulation via ANSI codes)
# Blue='\033[0;34m'
# Purple='\033[0;35m'
# Cyan='\033[0;36m'
# White='\033[0;37m'
RED = "\033[0;31m"
GREEN = "\033[0;32m"
YELLOW = "\033[0;33m"
NC = "\033[0m"  # No color

# Les conteneurs de chaque environnement, un fragment compose chacun (COMPOSE_FRAGMENTS).
# Dans aucune liste pour l'instant : `etl` (Mage AI), premier essai.
CONTAINERS = {
    "dev": [
        "data_mysql",
        "flyway",
        "phpmyadmin",
        "backend",
        "web",
        "dashboards",
        "assistant",
        "frontend",
    ],
    # Environnement de dev augmenté de GlitchTip pour essayer les alertes, traces et sondes.
    "monitoring": [
        "data_mysql",
        "flyway",
        "phpmyadmin",
        "backend",
        "web",
        "dashboards",
        "assistant",
        "frontend",
        "glitchtip_postgres",
        "glitchtip_valkey",
        "glitchtip",
        "glitchtip_worker",
    ],
    # Environnement de dev augmenté du service IA (Ollama, Qdrant, ai_service).
    "ia": [
        "data_mysql",
        "phpmyadmin",
        "backend",
        "web",
        "dashboards",
        "assistant",
        "frontend",
        "ollama",
        "ollama_init",
        "qdrant",
        "ai_service",
    ],
    # `socket_proxy` et `traefik` s'en vont avec TRAEFIK_MODE=none. phpMyAdmin ne publie son port
    # que sur la machine (deploy/compose/phpmyadmin.yml), sans passer par Traefik.
    "prod": [
        "socket_proxy",
        "traefik",
        "data_mysql",
        "flyway",
        "data_mysql_backup",
        "ade_ical_sync",
        "phpmyadmin",
        "backend",
        "web",
        "dashboards",
        "assistant",
        "glitchtip_postgres",
        "glitchtip_valkey",
        "glitchtip",
        "glitchtip_worker",
        "keycloak",
    ],
}
# Le dossier où chaque conteneur lit son .env (None : il n'en lit pas)
CONTAINER_APP_DIRS: dict[str, str | None] = {
    "socket_proxy": None,
    "traefik": None,
    "data_mysql": "database",
    "data_postgres": "database",
    "flyway": None,
    "data_mysql_backup": None,
    "ade_ical_sync": None,
    "etl": None,
    "phpmyadmin": None,
    "backend": "app/api",
    "web": None,
    "dashboards": "app/dashboards",
    "assistant": "app/assistant",
    "frontend": "lab/javascript/nextjs",
    "glitchtip_postgres": None,
    "glitchtip_valkey": None,
    "glitchtip": None,
    "glitchtip_worker": None,
    "keycloak": None,
    "ollama": None,
    "ollama_init": None,
    "qdrant": None,
    "ai_service": "app/assistant/service",
}
# Les dossiers servis sur le web : le .env n'y est jamais copié, et une ancienne copie y est
# supprimée ; leur conteneur reçoit ses variables par compose (`env_file`)
ENV_FREE_APP_DIRS = ["app/web"]
# Le fragment compose de chaque conteneur : le `compose.yaml` d'une application, dans son
# dossier, ou celui d'un service de la base et de l'exploitation, dans `deploy/compose/`
COMPOSE_FRAGMENTS = {
    "socket_proxy": "deploy/compose/socket_proxy.yml",
    "traefik": "deploy/compose/traefik.yml",
    "data_mysql": "deploy/compose/data_mysql.yml",
    "data_postgres": "deploy/compose/data_postgres.yml",
    "flyway": "deploy/compose/flyway.yml",
    "data_mysql_backup": "deploy/compose/data_mysql_backup.yml",
    "ade_ical_sync": "deploy/compose/ade_ical_sync.yml",
    "etl": "deploy/compose/etl.yml",
    "phpmyadmin": "deploy/compose/phpmyadmin.yml",
    "backend": "app/api/compose.yaml",
    "web": "app/web/compose.yaml",
    "dashboards": "app/dashboards/compose.yaml",
    "assistant": "app/assistant/compose.yaml",
    "frontend": "lab/javascript/nextjs/compose.yaml",
    "glitchtip_postgres": "deploy/compose/glitchtip_postgres.yml",
    "glitchtip_valkey": "deploy/compose/glitchtip_valkey.yml",
    "glitchtip": "deploy/compose/glitchtip.yml",
    "glitchtip_worker": "deploy/compose/glitchtip_worker.yml",
    "keycloak": "deploy/compose/keycloak.yml",
    "ollama": "deploy/compose/ollama.yml",
    "ollama_init": "deploy/compose/ollama_init.yml",
    "qdrant": "deploy/compose/qdrant.yml",
    "ai_service": "app/assistant/service/compose.yaml",
}


# compose lit aussi son .env, pour les variables qu'il interpole
def engine_containers(containers: list[str], db_engine: str) -> list[str]:
    """Les conteneurs de l'instance selon son moteur : PostgreSQL n'a pas phpMyAdmin."""
    if db_engine != "postgres":
        return list(containers)
    return ["data_postgres" if c == "data_mysql" else c for c in containers if c != "phpmyadmin"]


COMPOSE_DIR = "deploy"
PROD_ENV = "prod"
envs = {"dev", "monitoring", "ia", PROD_ENV}
