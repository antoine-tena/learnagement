#!/bin/sh
# Be careful don't use bash and bash command

cd /app

# dev : le code est monté, ses dépendances s'installent au démarrage. prod : elles sont dans
# l'image.
if [ "$ENV" != "prod" ]; then
    # L'environnement reste dans le conteneur, hors du code monté depuis la machine hôte ;
    # uv sync le remet à jour quand uv.lock change
    UV_PROJECT_ENVIRONMENT=/opt/docker_venv uv sync --frozen
fi

. /opt/docker_venv/bin/activate

python main.py
