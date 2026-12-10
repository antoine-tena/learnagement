#!/bin/sh
# Be careful don't use bash and bash command

cd /app

# dev : le code est monté, ses dépendances s'installent au démarrage. prod : elles sont dans
# l'image.
if [ "$ENV" != "prod" ]; then
    UV_PROJECT_ENVIRONMENT=/opt/docker_venv uv sync --frozen
fi

. /opt/docker_venv/bin/activate

exec learnagement-assistant-server
