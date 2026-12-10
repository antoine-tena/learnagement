#!/bin/sh

set -e

echo "PHP container starting..."

cd /var/www/html

# Les dépendances aux versions de composer.lock, jamais mises à jour au démarrage. En production,
# elles sont dans l'image, sans les outils de vérification (require-dev) ; ailleurs, vendor/ est
# partagé avec la machine du développeur, qui s'en sert pour vérifier le PHP (app/web/tools/run.sh).
if [ "$ENV" = "prod" ]; then
    if [ -f composer.json ] && [ ! -f vendor/autoload.php ]; then
        echo "ERROR: les dépendances de composer manquent dans l'image, reconstruisez-la (--rebuild)."
        exit 1
    fi
elif [ -f composer.json ]; then
    echo "Installing Composer dependencies..."
    composer install --no-interaction
fi

echo "Starting Apache..."
exec apache2-foreground
