"""Chaque secret : changé ici avec son effet, ou à la main parce qu'un tiers le donne."""

from launcher.db_client import ENGINE_MYSQL, ENGINE_POSTGRES

JWT_KEY = "JWT_SIGNING_KEY"
# L'ancien nom de la clé des jetons, que le service IA lit encore : il la suit
JWT_KEY_ALIAS = "INSTANCE_SECRET"
BACKUP_KEY = "BACKUP_PASSWORD"
ADMINISTRATOR_KEY = "LEARNAGEMENT_ADMINISTRATOR_PASSWORD"
OIDC_SECRET_KEY = "OIDC_CLIENT_SECRET"
KEYCLOAK_KEY = "KEYCLOAK_ADMIN_PASSWORD"
GLITCHTIP_DB_KEY = "GLITCHTIP_DB_PASSWORD"
READONLY_TOKEN_KEY = "READONLY_SERVICE_TOKEN"

ENGINE_SECRETS = {
    ENGINE_MYSQL: ("MYSQL_ROOT_PASSWORD", "MYSQL_USER_PASSWORD", "MYSQL_API_USER_PASSWORD"),
    ENGINE_POSTGRES: ("POSTGRES_PASSWORD", "POSTGRES_API_PASSWORD"),
}

ROTATED_EFFECTS = {
    JWT_KEY: "clé des jetons : TOUTES les personnes connectées sont déconnectées",
    JWT_KEY_ALIAS: "ancien nom de la clé des jetons, pour le service IA",
    "NEXTAUTH_SECRET": "sessions du front Next.js (lab)",
    "INTERNAL_PROXY_SECRET": "entre le web et l'API",
    "CAS_SERVICE_TOKEN": "entre le web et l'API pour la connexion CAS",
    READONLY_TOKEN_KEY: "lecture seule de l'API : à retransmettre aux projets qui l'utilisent",
    ADMINISTRATOR_KEY: "compte administrator@lnm.fr, dans la base",
    "MYSQL_ROOT_PASSWORD": "compte root de la base",
    "MYSQL_USER_PASSWORD": "compte applicatif et de sauvegarde de la base",
    "MYSQL_API_USER_PASSWORD": "compte de l'API dans la base",
    "POSTGRES_PASSWORD": "compte administrateur de la base",
    "POSTGRES_API_PASSWORD": "compte de l'API dans la base",
    BACKUP_KEY: "nouvelle clé des sauvegardes ; l'ancienne ouvre toujours le dépôt",
    "QDRANT_API_KEY": "base vectorielle du service IA",
    "GLITCHTIP_SECRET_KEY": "sessions de GlitchTip",
    GLITCHTIP_DB_KEY: "base de GlitchTip",
    OIDC_SECRET_KEY: "client OpenID Connect, changé aussi dans Keycloak",
    KEYCLOAK_KEY: "administrateur de Keycloak",
}

_DESTINATION = "destination des sauvegardes : changer l'accès chez son hébergeur"
_WEBHOOK = "webhook : en créer un nouveau dans l'outil qui le reçoit, puis supprimer l'ancien"
THIRD_PARTY_INSTRUCTIONS = {
    "LLM_API_KEY": "la faire renouveler par l'administrateur du serveur LLM",
    "GROQ_API_KEY": "https://console.groq.com/keys : créer une clé, révoquer l'ancienne",
    "GOOGLE_MAPS_API_KEY": "https://console.cloud.google.com/google/maps-apis/credentials",
    "MONITORING_DSN": "dans GlitchTip : Project Settings, Client Keys, nouvelle clé",
    "BACKUP_ALERT_URL": _WEBHOOK,
    "ADE_ICAL_ALERT_URL": _WEBHOOK,
    "MONITORING_WEBHOOK_URL": _WEBHOOK,
    "GLITCHTIP_EMAIL_URL": "mot de passe SMTP : le faire changer par qui gère la messagerie",
    "BACKUP_REPOSITORY": _DESTINATION,
    "AWS_ACCESS_KEY_ID": _DESTINATION,
    "AWS_SECRET_ACCESS_KEY": _DESTINATION,
    "RESTIC_REST_PASSWORD": _DESTINATION,
    "ADE_ICAL_LINKS_FILE": "les liens du fichier portent des jetons : les régénérer dans ADE",
    "LEARNAGEMENT_API_TOKEN": "jeton des imports, périmé avec la clé des jetons : en reprendre un",
}


def rotated_names(values: dict[str, str], engine: str) -> list[str]:
    """Les secrets du `.env` à changer ; ceux de la base inutilisée restent, sa base avec eux."""
    unused = {name for other, names in ENGINE_SECRETS.items() if other != engine for name in names}
    return [
        name
        for name in ROTATED_EFFECTS
        if name not in unused and values.get(name, "") not in ("", name)
    ]


def third_party_names(values: dict[str, str]) -> list[str]:
    """Les secrets donnés par un tiers que cette instance a."""
    return [
        name
        for name in THIRD_PARTY_INSTRUCTIONS
        if values.get(name, "") not in ("", name, "/dev/null")
    ]
