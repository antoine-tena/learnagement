#!/usr/bin/env bash
# La sauvegarde quotidienne de la base, dans le conteneur data_mysql_backup.
#
#   backup.sh          tourne sans fin : une sauvegarde par jour à BACKUP_AT
#   backup.sh once     une sauvegarde tout de suite, puis s'arrête
#   backup.sh health   la sonde de santé : échoue si la dernière sauvegarde a raté
#                      ou date de plus de BACKUP_MAX_AGE_HOURS
#
# Chaque sauvegarde est un seul fichier, cohérent (--single-transaction) et compressé :
# /backup/learnagement_<AAAAMMJJ-HHMMSS>.sql.gz, écrit sous un nom temporaire puis renommé.
# L'état est dans /state : last_success (epoch de la dernière réussite), last_error.
#
# Copie hors du serveur : si /offsite est monté (BACKUP_OFFSITE_DIRECTORY, un partage de
# l'université, un stockage monté par rclone…), chaque sauvegarde y est recopiée et vérifiée,
# avec la même durée de conservation ; une copie ratée compte comme une sauvegarde ratée.
set -euo pipefail
umask 077 # les sauvegardes contiennent des données personnelles

BACKUP_DIRECTORY=/backup
STATE_DIRECTORY=/state
OFFSITE_DIRECTORY=/offsite
OFFSITE_MARKER=.learnagement-offsite
BACKUP_PREFIX=learnagement_
DEFAULT_RETENTION_DAYS=30
DEFAULT_DATA_RETENTION_DAYS=365
BACKUP_MAX_EXTRA_DAYS=31
DEFAULT_MAX_AGE_HOURS=26
SECONDS_PER_HOUR=3600

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') [backup] $*"; }

is_enabled() {
    case "${BACKUP:-false}" in
        1 | true | yes | y | on | oui) return 0 ;;
        *) return 1 ;;
    esac
}

dump_database() {
    local target="$1"
    MYSQL_PWD="$MYSQL_USER_PASSWORD" mysqldump \
        -h "$MYSQL_SERVER" -u "$MYSQL_USER_LOGIN" \
        --single-transaction --triggers --no-tablespaces --skip-comments \
        "$MYSQL_DB" | gzip -9 >"$target"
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

purge_old_backups() {
    local directory="$1" days
    days="$(effective_backup_retention_days)"
    find "$directory" -maxdepth 1 -name "${BACKUP_PREFIX}*.sql.gz" \
        -mtime "+$days" -print -delete | sed 's/^/[backup] supprimée : /'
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

# Le dossier hors du serveur n'est utilisé que s'il porte le fichier OFFSITE_MARKER, posé par
# celui qui le branche : un montage absent ne laisse alors qu'un dossier vide, sans marqueur,
# et la copie échoue au lieu d'écrire sur le disque du serveur.
has_offsite() {
    [[ "${BACKUP_OFFSITE:-false}" == true ]]
}

copy_offsite() {
    local source="$1" name copy
    name="$(basename "$source")"
    copy="$OFFSITE_DIRECTORY/$name"
    [[ -f "$OFFSITE_DIRECTORY/$OFFSITE_MARKER" ]] || return 1
    cp "$source" "$copy.part" && gzip -t "$copy.part" && mv "$copy.part" "$copy" || {
        rm -f "$copy.part"
        return 1
    }
    log "copie hors du serveur écrite : $name"
    purge_old_backups "$OFFSITE_DIRECTORY"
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

backup_once() {
    local stamp target part
    stamp="$(date '+%Y%m%d-%H%M%S')"
    target="$BACKUP_DIRECTORY/${BACKUP_PREFIX}${stamp}.sql.gz"
    part="$target.part"
    if ! dump_database "$part" || ! gzip -t "$part"; then
        rm -f "$part"
        alert "sauvegarde du $stamp ratée"
        return 1
    fi
    mv "$part" "$target"
    log "sauvegarde écrite : $(basename "$target") ($(du -h "$target" | cut -f1))"
    purge_old_backups "$BACKUP_DIRECTORY"
    if has_offsite && ! copy_offsite "$target"; then
        alert "copie hors du serveur du $stamp ratée (montage $OFFSITE_DIRECTORY, marqueur $OFFSITE_MARKER)"
        return 1
    fi
    date +%s >"$STATE_DIRECTORY/last_success"
    rm -f "$STATE_DIRECTORY/last_error"
    purge_personal_data || log "ÉCHEC : purge des données personnelles"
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
    health) health ;;
    "") run_forever ;;
    *)
        echo "usage : backup.sh [once|health]" >&2
        exit 2
        ;;
esac
