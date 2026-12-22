#!/usr/bin/env bash
# Le battement de la sauvegarde, appelé par « backup.sh health » quand elle est saine : un moniteur
# « Heartbeat » (GlitchTip) alerte quand ces appels cessent (sauvegarde ratée ou trop vieille,
# conteneur arrêté). Un suivi injoignable ne rend pas la sauvegarde malade : sortie toujours 0.
set -euo pipefail

# Sous le délai de la sonde de santé (10 s)
HEARTBEAT_TIMEOUT_SECONDS=5

[[ -n "${BACKUP_HEARTBEAT_URL:-}" ]] || exit 0
curl -fsS -m "$HEARTBEAT_TIMEOUT_SECONDS" -X POST "$BACKUP_HEARTBEAT_URL" >/dev/null 2>&1 ||
    echo "[backup] battement non envoyé à BACKUP_HEARTBEAT_URL"
