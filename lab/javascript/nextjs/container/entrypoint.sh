#!/bin/sh
set -e

pnpm install --frozen-lockfile

if [ "$ENV" = "prod" ] || [ "$FRONT_NEXTAUTH_PROTOCOL" = "https" ]; then
    exec pnpm exec next dev --experimental-https \
        --experimental-https-key "${DOCKER_SSL_EXTERNAL_DIR}/key.pem" \
        --experimental-https-cert "${DOCKER_SSL_EXTERNAL_DIR}/cert.pem"
else
    exec pnpm dev
fi
