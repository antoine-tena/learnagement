#!/bin/sh
# Be careful don't use bash and bash command

set -e

cd /app

# dev : le code est monté, ses dépendances s'installent au démarrage. prod : elles sont dans
# l'image.
if [ "$ENV" != "prod" ]; then
    # L'environnement reste dans le conteneur, hors du code monté depuis la machine hôte ;
    # uv sync le remet à jour quand uv.lock change
    UV_PROJECT_ENVIRONMENT=/opt/docker_venv uv sync --frozen
elif [ ! -x /opt/docker_venv/bin/python ]; then
    echo "ERROR: l'environnement Python manque dans l'image, reconstruisez-la (--rebuild)." >&2
    exit 1
fi

. /opt/docker_venv/bin/activate

exec python main.py
