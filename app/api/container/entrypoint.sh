#!/bin/sh
# Be careful don't use bash and bash command

set -e

cd /app

# dev : le code est monté, ses dépendances et ses tests passent au démarrage. prod : le code et
# ses dépendances sont dans l'image, qui ne contient ni les tests ni leurs outils.
if [ "$ENV" != "prod" ]; then
    # L'environnement reste dans le conteneur, hors du code monté depuis la machine hôte ;
    # uv sync le remet à jour quand uv.lock change
    UV_PROJECT_ENVIRONMENT=/opt/docker_venv uv sync --frozen
    . /opt/docker_venv/bin/activate
    pytest || { echo "Tests échoués"; }
elif [ ! -x /opt/docker_venv/bin/python ]; then
    echo "ERROR: l'environnement Python manque dans l'image, reconstruisez-la (--rebuild)." >&2
    exit 1
fi

. /opt/docker_venv/bin/activate

export API_WORKERS="${API_WORKERS:-1}"
exec python app.py
