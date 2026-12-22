#!/usr/bin/env bash
# La sauvegarde quotidienne de la base, dans le conteneur data_mysql_backup.
#
#   backup.sh          tourne sans fin : une sauvegarde par jour à BACKUP_AT
#   backup.sh once     une sauvegarde tout de suite, puis s'arrête
#   backup.sh check    vérifie l'intégrité du dépôt restic
#   backup.sh health   la sonde de santé : échoue si la dernière sauvegarde a raté
#                      ou date de plus de BACKUP_MAX_AGE_HOURS
#   backup.sh restore [snap]        charge un snapshot dans MySQL
#   backup.sh dump [snap]           écrit le SQL d'un snapshot sur stdout
#   backup.sh schema-version [snap] affiche la version Flyway du snapshot
#
# Chaque sauvegarde est un instantané restic chiffré et dédupliqué depuis mysqldump
# (--single-transaction), étiqueté par la version Flyway (schema:<version>), envoyé
# vers BACKUP_REPOSITORY (défaut : BACKUP_DIRECTORY).
set -euo pipefail
umask 077 # les sauvegardes contiennent des données personnelles

BACKUP_DIRECTORY="${BACKUP_DIRECTORY:-/backup}"
STATE_DIRECTORY="${STATE_DIRECTORY:-/state}"
DEFAULT_RETENTION_DAYS=30
DEFAULT_DATA_RETENTION_DAYS=365
BACKUP_MAX_EXTRA_DAYS=31
DEFAULT_MAX_AGE_HOURS=26
DEFAULT_CHECK_INTERVAL_SECONDS=$((7 * 24 * 3600))
SECONDS_PER_HOUR=3600
SCHEMA_TAG_PREFIX="schema:"
UNKNOWN_SCHEMA_VERSION="unknown"
BACKUP_TAG="learnagement"

RESTIC_REPOSITORY="${BACKUP_REPOSITORY:-$BACKUP_DIRECTORY}"
RESTIC_PASSWORD="${BACKUP_PASSWORD:-}"
RESTIC_CACHE_DIR="${RESTIC_CACHE_DIR:-$STATE_DIRECTORY/restic-cache}"
export RESTIC_REPOSITORY RESTIC_PASSWORD RESTIC_CACHE_DIR

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') [backup] $*"; }

is_enabled() {
    case "${BACKUP:-false}" in 1 | true | yes | y | on | oui) return 0 ;; *) return 1 ;; esac
}

warn_deprecated_env() {
    [[ -n "${BACKUP_OFFSITE:-}" && "${BACKUP_OFFSITE}" != "false" ]] && \
        log "AVERTISSEMENT : BACKUP_OFFSITE est obsolète (utilisez BACKUP_REPOSITORY) et sera retirée à la prochaine version."
    [[ -n "${BACKUP_OFFSITE_DIRECTORY:-}" && "${BACKUP_OFFSITE_DIRECTORY}" != "../database/backup-offsite" ]] && \
        log "AVERTISSEMENT : BACKUP_OFFSITE_DIRECTORY est obsolète (utilisez BACKUP_REPOSITORY) et sera retirée à la prochaine version."
    [[ -n "${BACKUP_RETENTION_DAYS:-}" ]] && \
        log "AVERTISSEMENT : BACKUP_RETENTION_DAYS est obsolète (rétention restic : 7j / 4sem / 12mois) et sera retirée à la prochaine version."
    return 0
}

alert() {
    local message="$1"
    echo "$(date +%s) $message" >"$STATE_DIRECTORY/last_error"
    log "ÉCHEC : $message"
    if [[ -n "${BACKUP_ALERT_URL:-}" ]]; then
        curl -fsS -m 30 --data-urlencode "message=Learnagement : $message" \
            "$BACKUP_ALERT_URL" >/dev/null 2>&1 || log "alerte non envoyée à BACKUP_ALERT_URL"
    fi
}

report_repo_error() {
    local mode="$1" message="$2"
    if [[ "$mode" == "readonly" ]]; then log "$message" >&2; else alert "$message"; fi
}

validate_repository() {
    local mode="${1:-alert}" msg=""
    case "${RESTIC_REPOSITORY,,}" in
        ftp:* | rclone::ftp* | rclone:ftp:*)
            msg="protocole FTP en clair interdit pour BACKUP_REPOSITORY (utilisez sftp: ou un montage sécurisé)" ;;
        scp:*)
            msg="protocole scp non géré directement par restic : utilisez sftp: (même canal SSH)" ;;
        rclone:*)
            command -v rclone >/dev/null 2>&1 || \
                msg="backend rclone demandé pour BACKUP_REPOSITORY mais rclone est absent" ;;
    esac
    [[ -z "$msg" ]] && return 0
    report_repo_error "$mode" "$msg"
    return 1
}

ensure_repository() {
    local mode="${1:-init}" rc=0
    local err_mode="alert"
    [[ "$mode" == "readonly" ]] && err_mode="readonly"
    validate_repository "$err_mode" || return 1
    [[ -n "$RESTIC_PASSWORD" ]] || { report_repo_error "$err_mode" "BACKUP_PASSWORD manquant"; return 1; }
    timeout "${BACKUP_CONNECT_TIMEOUT:-30}" restic cat config >/dev/null 2>&1 || rc=$?
    ((rc == 0)) && return 0
    if [[ "$mode" == "init" ]] && ((rc == 10)); then
        log "initialisation du dépôt restic"
        restic init >/dev/null 2>&1 || { alert "initialisation du dépôt restic impossible"; return 1; }
        return 0
    fi
    report_repo_error "$err_mode" "dépôt restic inaccessible ou mot de passe incorrect"
    return 1
}

current_schema_version() {
    local version
    version="$(MYSQL_PWD="$MYSQL_USER_PASSWORD" mysql \
        -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" -N -B "$MYSQL_DB" \
        -e "SELECT version FROM flyway_schema_history WHERE success = 1 AND version IS NOT NULL ORDER BY installed_rank DESC LIMIT 1;" \
        </dev/null 2>/dev/null || true)"
    version="$(printf '%s' "$version" | tr -d '[:space:]')"
    if [[ -z "$version" || "$version" == "NULL" ]]; then
        echo "$UNKNOWN_SCHEMA_VERSION"
        return 0
    fi
    echo "$version"
}

dump_and_backup() {
    local version
    version="$(current_schema_version)"
    if [[ "$version" == "$UNKNOWN_SCHEMA_VERSION" ]]; then
        log "AVERTISSEMENT : table flyway_schema_history absente ou vide, étiquette ${SCHEMA_TAG_PREFIX}${version}"
    fi
    MYSQL_PWD="$MYSQL_USER_PASSWORD" mysqldump \
        -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" \
        --single-transaction --triggers --no-tablespaces --skip-comments \
        "$MYSQL_DB" | restic backup --stdin --stdin-filename "learnagement.sql" \
        --tag "${SCHEMA_TAG_PREFIX}${version}" --tag "$BACKUP_TAG" >/dev/null 2>&1
}

snapshot_schema_version() {
    local snapshot="${1:-latest}" raw tag
    ensure_repository readonly || return 1
    raw="$(restic snapshots "$snapshot" --json 2>/dev/null)" || return 1
    if ! printf '%s' "$raw" | grep -q '"id"'; then
        log "snapshot restic introuvable : '$snapshot'" >&2
        return 1
    fi
    tag="$(printf '%s\n' "$raw" | grep -oE "\"${SCHEMA_TAG_PREFIX}[^\"]+\"" | tail -n 1 | tr -d '"' || true)"
    [[ -n "$tag" ]] && echo "${tag#"$SCHEMA_TAG_PREFIX"}" || echo "$UNKNOWN_SCHEMA_VERSION"
}

dump_snapshot() {
    local snapshot="${1:-latest}"
    ensure_repository readonly || return 1
    restic dump "$snapshot" "/learnagement.sql" 2>/dev/null
}

restore_backup() {
    local snapshot="${1:-latest}" version
    ensure_repository readonly || return 1
    version="$(snapshot_schema_version "$snapshot")" || return 1
    log "restauration du snapshot restic '$snapshot' (schéma : $version)"
    restic dump "$snapshot" "/learnagement.sql" 2>/dev/null | MYSQL_PWD="$MYSQL_USER_PASSWORD" mysql \
        -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" "$MYSQL_DB"
}

prune_old_snapshots() { restic forget --prune --keep-daily 7 --keep-weekly 4 --keep-monthly 12 >/dev/null 2>&1; }
check_repository() { restic check >/dev/null 2>&1; }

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
    purge_personal_data || log "ÉCHEC : purge des données personnelles"
}

effective_backup_retention_days() {
    local days="${BACKUP_RETENTION_DAYS:-$DEFAULT_RETENTION_DAYS}"
    local data_days="${DATA_RETENTION_DAYS:-$DEFAULT_DATA_RETENTION_DAYS}"
    local max_days=$((data_days + BACKUP_MAX_EXTRA_DAYS))
    if ((days > max_days)); then
        log "BACKUP_RETENTION_DAYS ($days) plafonné à DATA_RETENTION_DAYS + 1 mois ($max_days)" >&2
        days="$max_days"
    fi
    echo "$days"
}

purge_personal_data() {
    local data_days="${DATA_RETENTION_DAYS:-$DEFAULT_DATA_RETENTION_DAYS}"
    if [[ ! "$data_days" =~ ^[0-9]+$ ]]; then
        log "DATA_RETENTION_DAYS invalide : '$data_days'"
        return 1
    fi
    local today count
    today="$(TZ=Europe/Paris date '+%Y-%m-%d')"
    count="$(
        MYSQL_PWD="$MYSQL_USER_PASSWORD" mysql \
            -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" -N -B "$MYSQL_DB" <<SQL
START TRANSACTION;
CREATE TEMPORARY TABLE _purge_targets (id_etudiant INT PRIMARY KEY);
INSERT INTO _purge_targets (id_etudiant)
SELECT id_etudiant
FROM LNM_etudiant
WHERE anonymized_at IS NULL
  AND date_fin_scolarite IS NOT NULL
  AND date_fin_scolarite < DATE_SUB('$today', INTERVAL $data_days DAY);

DELETE a FROM CLASS_absence a
INNER JOIN _purge_targets t ON a.id_etudiant = t.id_etudiant;

DELETE c FROM LNM_calendar c
INNER JOIN _purge_targets t ON c.id_etudiant = t.id_etudiant;

UPDATE LNM_etudiant e
INNER JOIN _purge_targets t ON e.id_etudiant = t.id_etudiant
SET e.nom = 'ANONYME',
    e.prenom = CONCAT('ETU-', e.id_etudiant),
    e.mail = CONCAT('anonyme-', e.id_etudiant, '@anonymized.invalid'),
    e.login = NULL,
    e.password = NULL,
    e.password_updated = 0,
    e.intern_account = 0,
    e.anonymized_at = UTC_TIMESTAMP();

SELECT COUNT(*) FROM _purge_targets;
DROP TEMPORARY TABLE _purge_targets;
COMMIT;
SQL
    )" || return 1
    log "purge données personnelles : ${count:-0} étudiant(s) anonymisé(s)"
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
    (($(date +%s) - last < max_age)) || return 1
    "$BASH" "$(dirname "$0")/heartbeat.sh"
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
    restore) restore_backup "${2:-latest}" ;;
    dump) dump_snapshot "${2:-latest}" ;;
    schema-version) snapshot_schema_version "${2:-latest}" ;;
    check) ensure_repository && check_repository ;;
    health) health ;;
    "") run_forever ;;
    *)
        echo "usage : backup.sh [once|check|health|restore [snap]|dump [snap]|schema-version [snap]]" >&2
        exit 2 ;;
esac
