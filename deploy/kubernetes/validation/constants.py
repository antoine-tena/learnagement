"""Ce que la base Kubernetes promet : utilisateurs, ports, dépôts d'images et références externes."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = "deploy/kubernetes/base"
IMAGES_DIR = ROOT / "deploy" / "kubernetes" / "images"
NEXTJS_DIR = "lab/javascript/nextjs"
WORKFLOW_FILE = ".github/workflows/kubernetes-images.yml"

RENDERED_RESOURCE_COUNT = 15
APPLICATIONS = ("backend", "front-php", "front-nextjs", "front-dash")
FRONTENDS = ("front-php", "front-nextjs", "front-dash")
PROBE_NAMES = ("startupProbe", "readinessProbe", "livenessProbe")
HEALTH_PATH = "/health"
IMAGE_PLACEHOLDER_TAG = "REPLACE_WITH_BUILT_IMAGE"
MYSQL_PORT = 3306
BACKEND_PORT = 4000
DNS_PORT = 53
NAME_LABEL = "app.kubernetes.io/name"

EXPECTED_UIDS = {
    "backend": 10001,
    "front-php": 33,
    "front-nextjs": 1000,
    "front-dash": 10001,
}
# Les motifs que chaque `Containerfile.containerignore` garde, pour qu'aucun secret n'entre dans une image.
IMAGE_CONTEXT_ENV_PATTERNS = ("**/.env", "**/.env.*", "**/*.pem", "**/*.key")
# Par image : dossier, port exposé, utilisateur d'exécution, début de la commande de démarrage.
IMAGE_CONTRACTS = {
    "backend": ("backend", 4000, "USER 10001:10001", 'CMD ["python", "app.py"]'),
    "front-php": (
        "front-php",
        8080,
        "USER www-data:www-data",
        'CMD ["apache2-foreground"]',
    ),
    "front-nextjs": (
        "front-nextjs",
        3000,
        "USER node",
        'CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0"]',
    ),
    "front-dash": (
        "front-dash",
        8050,
        "USER 10001:10001",
        'CMD ["gunicorn", "--bind", "0.0.0.0:8050"',
    ),
}
IMAGE_REPOSITORIES = {
    "backend": "learnagement/backend-k8s",
    "front-php": "learnagement/front-php-k8s",
    "front-nextjs": "learnagement/front-nextjs",
    "front-dash": "learnagement/front-dash",
}
# Les Secrets et ConfigMap que le cluster doit fournir : la base n'en contient aucun.
EXTERNAL_REFERENCES = {
    ("Secret", "learnagement-database-credentials"),
    ("Secret", "learnagement-auth-secrets"),
    ("Secret", "learnagement-php-runtime"),
    ("ConfigMap", "learnagement-app-config"),
}
