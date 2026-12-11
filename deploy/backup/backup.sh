#!/usr/bin/env bash
# La sauvegarde quotidienne de la base, dans le conteneur data_mysql_backup.
#
#   backup.sh          tourne sans fin : une sauvegarde par jour à BACKUP_AT
#   backup.sh once     une sauvegarde tout de suite, puis s'arrête
#   backup.sh check    vérifie l'intégrité du dépôt restic
#   backup.sh health   la sonde de santé : échoue si la dernière sauvegarde a raté
#                      ou date de plus de BACKUP_MAX_AGE_HOURS
#
# Chaque sauvegarde est un instantané restic chiffré et dédupliqué depuis mysqldump
# (--single-transaction), envoyé vers BACKUP_REPOSITORY (défaut : BACKUP_DIRECTORY).
# L'état est dans /state : last_success, last_check (epoch), last_error.
set -euo pipefail
umask 077 # les sauvegardes contiennent des données personnelles

BACKUP_DIRECTORY="${BACKUP_DIRECTORY:-/backup}"
STATE_DIRECTORY="${STATE_DIRECTORY:-/state}"
DEFAULT_MAX_AGE_HOURS=26
DEFAULT_CHECK_INTERVAL_SECONDS=$((7 * 24 * 3600))
SECONDS_PER_HOUR=3600

RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-$BACKUP_DIRECTORY}"
RESTIC_PASSWORD="${BACKUP_PASSWORD:-}"
RESTIC_CACHE_DIR="${RESTIC_CACHE_DIR:-$STATE_DIRECTORY/restic-cache}"
export RESTIC_REPOSITORY RESTIC_PASSWORD RESTIC_CACHE_DIR

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') [backup] $*"; }

is_enabled() {
    case "${BACKUP:-false}" in
        1 | true | yes | y | on | oui) return 0 ;;
        *) return 1 ;;
    esac
}

warn_deprecated_env() {
    if [[ -n "${BACKUP_OFFSITE:-}" && "${BACKUP_OFFSITE}" != "false" ]]; then
        log "AVERTISSEMENT : BACKUP_OFFSITE est obsolète (utilisez BACKUP_REPOSITORY) et sera retirée à la prochaine version."
    fi
    if [[ -n "${BACKUP_OFFSITE_DIRECTORY:-}" && "${BACKUP_OFFSITE_DIRECTORY}" != "../database/backup-offsite" ]]; then
        log "AVERTISSEMENT : BACKUP_OFFSITE_DIRECTORY est obsolète (utilisez BACKUP_REPOSITORY) et sera retirée à la prochaine version."
    fi
    if [[ -n "${BACKUP_RETENTION_DAYS:-}" ]]; then
        log "AVERTISSEMENT : BACKUP_RETENTION_DAYS est obsolète (rétention restic : 7j / 4sem / 12mois) et sera retirée à la prochaine version."
    fi
}

alert() {
    local message="$1"
    echo "$(date +%s) $message" >"$STATE_DIRECTORY/last_error"
    log "ÉCHEC : $message"
    if [[ -n "${BACKUP_ALERT_URL:-}" ]]; then
        curl -fsS -m 30 --data-urlencode "message=Learnagement : $message" \
            "$BACKUP_ALERT_URL" >/dev/null || log "alerte non envoyée à BACKUP_ALERT_URL"
    fi
}

ensure_repository() {
    if [[ -z "$RESTIC_PASSWORD" ]]; then
        alert "BACKUP_PASSWORD manquant"
        return 1
    fi
    local rc=0
    timeout "${BACKUP_CONNECT_TIMEOUT:-30}" restic cat config >/dev/null 2>&1 || rc=$?
    if ((rc == 0)); then
        return 0
    elif ((rc == 10)); then
        log "initialisation du dépôt restic"
        if ! restic init >/dev/null; then
            alert "initialisation du dépôt restic impossible"
            return 1
        fi
        return 0
    else
        alert "dépôt restic inaccessible ou mot de passe incorrect"
        return 1
    fi
}

dump_and_backup() {
    MYSQL_PWD="$MYSQL_USER_PASSWORD" mysqldump \
        -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" \
        --single-transaction --triggers --no-tablespaces --skip-comments \
        "$MYSQL_DB" | restic backup --stdin --stdin-filename "learnagement.sql" >/dev/null
}

prune_old_snapshots() {
    restic forget --prune \
        --keep-daily 7 \
        --keep-weekly 4 \
        --keep-monthly 12 >/dev/null
}

check_repository() {
    restic check >/dev/null
}

maybe_check_repository() {
    local now last_check interval
    now="$(date +%s)"
    last_check="$(cat "$STATE_DIRECTORY/last_check" 2>/dev/null || echo 0)"
    interval="${BACKUP_CHECK_INTERVAL_SECONDS:-$DEFAULT_CHECK_INTERVAL_SECONDS}"
    if ((now - last_check >= interval)); then
        log "vérification hebdomadaire du dépôt restic"
        check_repository || return 1
        echo "$now" >"$STATE_DIRECTORY/last_check"
    fi
}

backup_once() {
    local stamp
    stamp="$(date '+%Y%m%d-%H%M%S')"
    warn_deprecated_env
    ensure_repository || return 1
    if ! dump_and_backup; then
        alert "sauvegarde du $stamp ratée"
        return 1
    fi
    log "sauvegarde restic effectuée ($stamp)"
    if ! prune_old_snapshots; then
        alert "purge restic du $stamp ratée"
        return 1
    fi
    if ! maybe_check_repository; then
        alert "vérification du dépôt restic du $stamp ratée"
        return 1
    fi
    date +%s >"$STATE_DIRECTORY/last_success"
    rm -f "$STATE_DIRECTORY/last_error"
}

seconds_until_next_run() {
    local at="${BACKUP_AT:-00:00}" now next
    now="$(date +%s)"
    next="$(date -d "today $at" +%s)"
    if ((next <= now)); then
        next="$(date -d "tomorrow $at" +%s)"
    fi
    echo $((next - now))
}

health() {
    is_enabled || return 0
    [[ ! -f "$STATE_DIRECTORY/last_error" ]] || return 1
    local last max_age
    last="$(cat "$STATE_DIRECTORY/last_success" 2>/dev/null || echo 0)"
    max_age=$((${BACKUP_MAX_AGE_HOURS:-$DEFAULT_MAX_AGE_HOURS} * SECONDS_PER_HOUR))
    (($(date +%s) - last < max_age))
}

run_forever() {
    if ! is_enabled; then
        log "désactivée (BACKUP n'est pas à true)"
        exec sleep infinity
    fi
    warn_deprecated_env
    date -d "today ${BACKUP_AT:-00:00}" >/dev/null || {
        log "BACKUP_AT invalide : '${BACKUP_AT:-}' (attendu HH:MM)"
        exit 1
    }
    [[ -f "$STATE_DIRECTORY/last_success" ]] || backup_once || true
    while true; do
        local delay
        delay="$(seconds_until_next_run)"
        log "prochaine sauvegarde dans $((delay / 60)) min (à ${BACKUP_AT:-00:00})"
        sleep "$delay"
        backup_once || true
    done
}

mkdir -p "$STATE_DIRECTORY"
case "${1:-}" in
    once) backup_once ;;
    check)
        ensure_repository && check_repository
        ;;
    health) health ;;
    "") run_forever ;;
    *)
        echo "usage : backup.sh [once|check|health]" >&2
        exit 2
        ;;
esac
