# Les clés du dépôt restic, lancé par rotate-secrets dans le conteneur data_mysql_backup :
#   bash -c "$(cat restic_keys.sh)" keys check|add|current|remove <id>|verify
# Les deux mots de passe arrivent sur l'entrée standard (ancien, puis nouveau), jamais en
# argument. L'ancienne clé reste : les sauvegardes d'avant s'ouvrent avec les deux.
set -euo pipefail
export RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-${BACKUP_DIRECTORY:-/backup}}"
export RESTIC_CACHE_DIR="${RESTIC_CACHE_DIR:-${STATE_DIRECTORY:-/state}/restic-cache}"
IFS= read -r old_password
IFS= read -r new_password
# Code de sortie de restic quand le dépôt n'existe pas encore
MISSING_REPOSITORY=10

status_of() {
    local rc=0
    RESTIC_PASSWORD="$1" restic cat config >/dev/null 2>&1 || rc=$?
    echo "$rc"
}

case "$1" in
    check)
        rc="$(status_of "$old_password")"
        if [[ "$rc" != 0 && "$rc" != "$MISSING_REPOSITORY" ]]; then
            echo "le dépôt restic ne s'ouvre pas avec BACKUP_PASSWORD (code $rc)" >&2
            exit 1
        fi ;;
    add)
        [[ "$(status_of "$new_password")" == 0 ]] && exit 0
        if [[ "$(status_of "$old_password")" == "$MISSING_REPOSITORY" ]]; then
            RESTIC_PASSWORD="$old_password" restic init >/dev/null
        fi
        umask 077
        key_file="$(mktemp)"
        trap 'rm -f "$key_file"' EXIT
        printf '%s' "$new_password" >"$key_file"
        RESTIC_PASSWORD="$old_password" restic key add --retry-lock 5m \
            --new-password-file "$key_file" >/dev/null ;;
    current)
        [[ "$(status_of "$new_password")" == 0 ]] || exit 0
        RESTIC_PASSWORD="$new_password" restic key list --json ;;
    remove)
        RESTIC_PASSWORD="$old_password" restic key remove --retry-lock 5m "$2" >/dev/null ;;
    verify)
        [[ "$(status_of "$new_password")" == 0 && "$(status_of "$old_password")" == 0 ]] ;;
    *)
        echo "usage : keys check|add|current|remove <id>|verify" >&2
        exit 2 ;;
esac
