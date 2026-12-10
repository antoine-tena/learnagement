use chrono::{DateTime, NaiveDateTime, SecondsFormat, Utc};
use chrono_tz::Europe::Paris;
use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::sync::LazyLock;

static UNFOLD_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\r?\n[ \t]").unwrap());
static UNESCAPE_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\\(.)").unwrap());
static PROVISOIRE_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\(provisoire\)").unwrap());
static WS_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\s+").unwrap());
static ROOM_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^(?P<nom>.*?)\s*\((?P<cap>\d+)\s*pl\.\)\s*$").unwrap());
static ROOM_ID_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^(?P<bat>[A-Z])-(?P<salle>\S+)").unwrap());
static GROUP_ITEM_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*$").unwrap());
static UID_HEX_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^ADE60([0-9a-fA-F]+)$").unwrap());
static UID_TAIL_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"-(\d+)-(\d+)-(\d+)$").unwrap());
static TITLE_TYPE_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^(?P<titre>.*?)\s*\((?P<type>[^()]*)\)\s*$").unwrap());
static TAIL_EXPORT_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^([^)]*)\)").unwrap());
static ESCAPED_NL_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\\[nN]").unwrap());
static ESCAPED_NL_RUN_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(\\[nN])+").unwrap());
static CODE_RAW_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"([A-Z]{2,5})\s?(\d{3})").unwrap());

#[derive(Debug, Clone, Deserialize)]
pub struct Refs {
    pub enseignants: Vec<String>,
    pub salles: Vec<String>,
    pub groupes: Vec<String>,
    pub filieres: Vec<String>,
    pub statuts: Vec<String>,
    pub types_cours: Vec<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct ImportErrorPayload {
    pub message: String,
    pub details: Option<Value>,
}

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Room {
    pub nom: String,
    pub capacite: Option<i64>,
    pub batiment: Option<String>,
    pub salle: Option<String>,
    pub distanciel: bool,
    pub connue: bool,
}

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Group {
    pub nom: String,
    pub connu: bool,
    pub filiere: Option<String>,
    pub filiere_connue: bool,
    pub statut: Option<String>,
    pub annee: Option<i64>,
    pub sous_groupe: Option<String>,
}

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Teacher {
    pub nom: String,
    pub provisoire: bool,
}

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Description {
    pub titre: Option<String>,
    pub type_cours: Option<String>,
    pub type_connu: Option<bool>,
    pub groupes: Vec<Group>,
    pub enseignants: Vec<Teacher>,
    pub ressources: Vec<String>,
    pub non_classes: Vec<String>,
    pub export_le: Option<String>,
    pub nom_module: Option<String>,
    pub code_ue: Option<String>,
    pub extra: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct Event {
    pub uid: Option<String>,
    pub id_activite: Option<i64>,
    pub uid_indices: Option<Vec<i64>>,
    pub resume: String,
    pub code_matiere: Option<String>,
    pub titre: Option<String>,
    pub nom_module: Option<String>,
    pub code_ue: Option<String>,
    pub type_cours: Option<String>,
    pub type_connu: Option<bool>,
    pub debut: String,
    pub fin: String,
    pub debut_utc: String,
    pub fin_utc: String,
    pub date: String,
    pub jour_semaine: String,
    pub duree_minutes: i64,
    pub salles: Vec<Room>,
    pub enseignants: Vec<Teacher>,
    pub groupes: Vec<Group>,
    pub filieres: Vec<String>,
    pub statuts: Vec<String>,
    pub ressources: Vec<String>,
    pub non_classes: Vec<String>,
    pub extra: Option<String>,
    pub export_le: Option<String>,
    pub cree_le: Option<String>,
    pub modifie_le: Option<String>,
    pub dtstamp: Option<String>,
    pub sequence: Option<i64>,
}

#[derive(Debug, Clone, Serialize)]
pub struct AnalyserResult {
    pub raw: Vec<HashMap<String, String>>,
    pub events: Vec<Event>,
    pub filiere: String,
    pub hors: Vec<Event>,
}

pub fn unfold(text: &str) -> String {
    UNFOLD_RE.replace_all(text, "").into_owned()
}

pub fn unescape(s: &str) -> String {
    UNESCAPE_RE
        .replace_all(s, |caps: &regex::Captures<'_>| {
            let ch = &caps[1];
            if ch == "n" || ch == "N" { "\n" } else { ch }.to_string()
        })
        .into_owned()
}

pub fn norm(s: &str) -> String {
    let without_prov = PROVISOIRE_RE.replace_all(s, "");
    let collapsed = WS_RE.replace_all(&without_prov, " ");
    collapsed.trim().to_lowercase()
}

pub fn parse_vevents(text: &str) -> Vec<HashMap<String, String>> {
    let mut events = Vec::new();
    let mut cur: Option<HashMap<String, String>> = None;
    for line in unfold(text).lines() {
        if line == "BEGIN:VEVENT" {
            cur = Some(HashMap::new());
        } else if line == "END:VEVENT" {
            if let Some(ev) = cur.take() {
                events.push(ev);
            }
        } else if let Some(ref mut map) = cur
            && let Some((name, value)) = line.split_once(':')
        {
            let key = name.split(';').next().unwrap_or("").to_uppercase();
            map.insert(key, value.to_string());
        }
    }
    events
}

pub fn parse_dt_utc(value: &str) -> Result<DateTime<Utc>, String> {
    let ndt = NaiveDateTime::parse_from_str(value, "%Y%m%dT%H%M%SZ")
        .map_err(|e| format!("date invalide ({e})"))?;
    Ok(DateTime::<Utc>::from_naive_utc_and_offset(ndt, Utc))
}

pub fn valider_ics(text: &str) -> Result<Vec<HashMap<String, String>>, ImportErrorPayload> {
    let t = text.trim();
    if !t.starts_with("BEGIN:VCALENDAR") || !t.ends_with("END:VCALENDAR") {
        let preview: String = t.chars().take(300).collect();
        return Err(ImportErrorPayload {
            message: "Le contenu reçu n'est pas un calendrier iCal (BEGIN/END:VCALENDAR absent). Page de connexion ou d'erreur ?".to_string(),
            details: Some(json!({ "debut_du_contenu": preview })),
        });
    }
    let raw = parse_vevents(text);
    if raw.is_empty() {
        return Err(ImportErrorPayload {
            message: "Le calendrier ne contient aucun événement (VEVENT).".to_string(),
            details: None,
        });
    }

    let mut problemes = Vec::new();
    for (i, e) in raw.iter().enumerate() {
        let uid = e.get("UID").map(String::as_str).unwrap_or("?");
        for champ in ["UID", "SUMMARY", "DTSTART", "DTEND"] {
            if e.get(champ).is_none_or(String::is_empty) {
                problemes.push(format!("événement #{i} ({uid}) : champ {champ} manquant"));
            }
        }
        if let (Some(dtstart), Some(dtend)) = (e.get("DTSTART"), e.get("DTEND")) {
            match (parse_dt_utc(dtstart), parse_dt_utc(dtend)) {
                (Ok(s), Ok(end)) => {
                    if end <= s {
                        problemes.push(format!("événement #{i} ({uid}) : fin <= début"));
                    }
                }
                (Err(err), _) | (_, Err(err)) => {
                    problemes.push(format!("événement #{i} ({uid}) : {err}"));
                }
            }
        }
    }

    if !problemes.is_empty() {
        let count = problemes.len();
        problemes.truncate(50);
        return Err(ImportErrorPayload {
            message: format!("{count} problème(s) de structure iCal"),
            details: Some(json!({ "problemes": problemes })),
        });
    }
    Ok(raw)
}

fn split_unescaped_commas(raw: &str) -> Vec<&str> {
    let mut parts = Vec::new();
    let mut start = 0;
    let bytes = raw.as_bytes();
    for (i, &b) in bytes.iter().enumerate() {
        if b == b',' && (i == 0 || bytes[i - 1] != b'\\') {
            parts.push(&raw[start..i]);
            start = i + 1;
        }
    }
    parts.push(&raw[start..]);
    parts
}

pub fn parse_rooms(raw_location: &str, known_rooms: &HashSet<String>) -> Vec<Room> {
    let mut rooms = Vec::new();
    for part in split_unescaped_commas(raw_location) {
        let unescaped = unescape(part);
        let trimmed = unescaped.trim();
        if trimmed.is_empty() {
            continue;
        }
        let (nom, capacite) = if let Some(caps) = ROOM_RE.captures(trimmed) {
            (caps["nom"].to_string(), caps["cap"].parse::<i64>().ok())
        } else {
            (trimmed.to_string(), None)
        };
        let (batiment, salle) = if let Some(caps) = ROOM_ID_RE.captures(&nom) {
            (
                Some(caps["bat"].to_string()),
                Some(caps["salle"].to_string()),
            )
        } else {
            (None, None)
        };
        let distanciel = nom.to_lowercase().starts_with("distanciel");
        let connue = known_rooms.contains(&norm(&nom));
        rooms.push(Room {
            nom,
            capacite,
            batiment,
            salle,
            distanciel,
            connue,
        });
    }
    rooms
}

pub fn parse_group(
    name: &str,
    filieres: &HashSet<String>,
    statuts: &HashSet<String>,
    connu: bool,
) -> Group {
    let tokens: Vec<&str> = name.split(['-', '_']).filter(|t| !t.is_empty()).collect();
    let mut statut: Option<String> = None;
    let mut annee: Option<i64> = None;
    let mut reste: Vec<&str> = Vec::new();
    if tokens.len() > 1 {
        for &t in &tokens[1..] {
            let upper = t.to_uppercase();
            if statuts.contains(&upper) {
                statut = Some(upper);
            } else if t.chars().all(|c| c.is_ascii_digit()) && annee.is_none() {
                annee = t.parse::<i64>().ok();
            } else {
                reste.push(t);
            }
        }
    }
    let filiere = tokens.first().map(|s| (*s).to_string());
    let filiere_connue = filiere.as_ref().is_some_and(|f| filieres.contains(f));
    let sous_groupe = if reste.is_empty() {
        None
    } else {
        Some(reste.join("-"))
    };
    Group {
        nom: name.to_string(),
        connu,
        filiere,
        filiere_connue,
        statut,
        annee,
        sous_groupe,
    }
}

pub fn looks_like_group(item: &str, filieres: &HashSet<String>) -> bool {
    if !GROUP_ITEM_RE.is_match(item) {
        return false;
    }
    item.split(['-', '_'])
        .next()
        .is_some_and(|first| filieres.contains(first))
}

pub fn decode_uid(uid: &str) -> (Option<i64>, Option<[i64; 2]>) {
    let Some(caps) = UID_HEX_RE.captures(uid) else {
        return (None, None);
    };
    let hex_str = &caps[1];
    if !hex_str.len().is_multiple_of(2) {
        return (None, None);
    }
    let mut bytes = Vec::with_capacity(hex_str.len() / 2);
    for i in (0..hex_str.len()).step_by(2) {
        let Ok(b) = u8::from_str_radix(&hex_str[i..i + 2], 16) else {
            return (None, None);
        };
        if !b.is_ascii() {
            return (None, None);
        }
        bytes.push(b);
    }
    let Ok(decoded) = String::from_utf8(bytes) else {
        return (None, None);
    };
    if let Some(m) = UID_TAIL_RE.captures(&decoded)
        && let (Ok(a), Ok(b), Ok(c)) = (
            m[1].parse::<i64>(),
            m[2].parse::<i64>(),
            m[3].parse::<i64>(),
        )
    {
        return (Some(a), Some([b, c]));
    }
    (None, None)
}

pub fn parse_description(raw: &str, refs: &Refs) -> Description {
    let groups_idx: HashMap<String, &str> = refs
        .groupes
        .iter()
        .map(|g| (g.to_lowercase(), g.as_str()))
        .collect();
    let teachers_idx: HashMap<String, &str> = refs
        .enseignants
        .iter()
        .map(|t| (norm(t), t.as_str()))
        .collect();
    let filieres: HashSet<String> = refs.filieres.iter().cloned().collect();
    let statuts: HashSet<String> = refs.statuts.iter().map(|s| s.to_uppercase()).collect();

    let (head_raw, mut tail_raw) = match raw.split_once("(Exporté le:") {
        Some((h, t)) => (h, t),
        None => (raw, ""),
    };

    let lines: Vec<String> = ESCAPED_NL_RE
        .split(head_raw)
        .map(|l| unescape(l).trim().to_string())
        .collect();
    let first = lines.first().map(String::as_str).unwrap_or("");
    let (titre_str, type_raw) = if let Some(m) = TITLE_TYPE_RE.captures(first) {
        let tr = m["type"].trim();
        (
            m["titre"].trim().to_string(),
            if tr.is_empty() {
                None
            } else {
                Some(tr.to_string())
            },
        )
    } else {
        (first.to_string(), None)
    };

    let mut groupes = Vec::new();
    let mut enseignants = Vec::new();
    let mut ressources = Vec::new();
    let mut non_classes = Vec::new();

    for it in lines.iter().skip(1).filter(|l| !l.is_empty()) {
        let it_cf = it.to_lowercase();
        if let Some(&canon) = groups_idx.get(&it_cf) {
            groupes.push(parse_group(canon, &filieres, &statuts, true));
        } else if let Some(&canon) = teachers_idx.get(&norm(it)) {
            enseignants.push(Teacher {
                nom: canon.to_string(),
                provisoire: PROVISOIRE_RE.is_match(it),
            });
        } else if looks_like_group(it, &filieres) {
            groupes.push(parse_group(it, &filieres, &statuts, false));
        } else if it.chars().all(|c| c.is_ascii_digit()) {
            ressources.push(it.clone());
        } else {
            non_classes.push(it.clone());
        }
    }

    let mut export_le = None;
    if let Some(m) = TAIL_EXPORT_RE.captures(tail_raw) {
        export_le = Some(m[1].trim().to_string());
        if let Some(full) = m.get(0) {
            tail_raw = &tail_raw[full.end()..];
        }
    }

    let mut parts: Vec<String> = tail_raw
        .split(r"\,")
        .map(|p| ESCAPED_NL_RUN_RE.replace_all(p, " ").trim().to_string())
        .collect();
    while parts.len() < 3 {
        parts.push(String::new());
    }

    let type_connu = type_raw
        .as_ref()
        .map(|tr| refs.types_cours.iter().any(|tc| tc == tr));

    Description {
        titre: if titre_str.is_empty() {
            None
        } else {
            Some(titre_str)
        },
        type_cours: type_raw,
        type_connu,
        groupes,
        enseignants,
        ressources,
        non_classes,
        export_le,
        nom_module: if parts[0].is_empty() {
            None
        } else {
            Some(parts[0].clone())
        },
        code_ue: if parts[1].is_empty() {
            None
        } else {
            Some(parts[1].clone())
        },
        extra: if parts[2].is_empty() {
            None
        } else {
            Some(parts[2].clone())
        },
    }
}

fn find_code_matiere(text: &str) -> Option<String> {
    let bytes = text.as_bytes();
    for caps in CODE_RAW_RE.captures_iter(text) {
        let full = caps.get(0)?;
        let before_ok = full.start() == 0 || !bytes[full.start() - 1].is_ascii_alphabetic();
        let after_ok = full.end() == bytes.len() || !bytes[full.end()].is_ascii_digit();
        if before_ok && after_ok {
            return Some(format!("{}{}", &caps[1], &caps[2]));
        }
    }
    None
}

pub fn convert_event(
    ev: &HashMap<String, String>,
    refs: &Refs,
    known_rooms: &HashSet<String>,
) -> Result<Event, String> {
    let start = parse_dt_utc(ev.get("DTSTART").map(String::as_str).unwrap_or(""))?;
    let end = parse_dt_utc(ev.get("DTEND").map(String::as_str).unwrap_or(""))?;
    let desc = parse_description(
        ev.get("DESCRIPTION").map(String::as_str).unwrap_or(""),
        refs,
    );
    let summary = unescape(ev.get("SUMMARY").map(String::as_str).unwrap_or(""))
        .trim()
        .to_string();
    let code_matiere = desc
        .titre
        .as_deref()
        .and_then(find_code_matiere)
        .or_else(|| find_code_matiere(&summary));

    let start_l = start.with_timezone(&Paris);
    let end_l = end.with_timezone(&Paris);
    let uid = ev.get("UID").cloned();
    let (id_activite, uid_indices) = uid.as_deref().map(decode_uid).unwrap_or((None, None));

    let filieres: BTreeSet<String> = desc
        .groupes
        .iter()
        .filter_map(|g| g.filiere.clone())
        .collect();
    let statuts: BTreeSet<String> = desc
        .groupes
        .iter()
        .filter_map(|g| g.statut.clone())
        .collect();

    let sequence = ev
        .get("SEQUENCE")
        .filter(|s| !s.is_empty() && s.chars().all(|c| c.is_ascii_digit()))
        .and_then(|s| s.parse::<i64>().ok());

    Ok(Event {
        uid,
        id_activite,
        uid_indices: uid_indices.map(|a| a.to_vec()),
        resume: summary,
        code_matiere,
        titre: desc.titre,
        nom_module: desc.nom_module,
        code_ue: desc.code_ue,
        type_cours: desc.type_cours,
        type_connu: desc.type_connu,
        debut: start_l.to_rfc3339_opts(SecondsFormat::Secs, false),
        fin: end_l.to_rfc3339_opts(SecondsFormat::Secs, false),
        debut_utc: start.to_rfc3339_opts(SecondsFormat::Secs, false),
        fin_utc: end.to_rfc3339_opts(SecondsFormat::Secs, false),
        date: start_l.format("%Y-%m-%d").to_string(),
        jour_semaine: start_l.format("%A").to_string(),
        duree_minutes: (end - start).num_seconds() / 60,
        salles: parse_rooms(
            ev.get("LOCATION").map(String::as_str).unwrap_or(""),
            known_rooms,
        ),
        enseignants: desc.enseignants,
        groupes: desc.groupes,
        filieres: filieres.into_iter().collect(),
        statuts: statuts.into_iter().collect(),
        ressources: desc.ressources,
        non_classes: desc.non_classes,
        extra: desc.extra,
        export_le: desc.export_le,
        cree_le: ev.get("CREATED").cloned(),
        modifie_le: ev.get("LAST-MODIFIED").cloned(),
        dtstamp: ev.get("DTSTAMP").cloned(),
        sequence,
    })
}

pub fn detecter_filiere(
    events: &[Event],
    attendue: Option<&str>,
    tolerance: usize,
) -> Result<(String, Vec<Event>), ImportErrorPayload> {
    let mut compteur: BTreeMap<String, usize> = BTreeMap::new();
    for ev in events {
        for f in &ev.filieres {
            *compteur.entry(f.clone()).or_insert(0) += 1;
        }
    }
    if compteur.is_empty() {
        return Err(ImportErrorPayload {
            message: "Aucune filière détectable dans les groupes des événements.".to_string(),
            details: Some(json!({
                "astuce": "Compléter la liste 'groupes' / 'filieres' de la configuration."
            })),
        });
    }

    let filiere = if let Some(att) = attendue {
        att.to_string()
    } else {
        let mut ranked: Vec<(&String, &usize)> = compteur.iter().collect();
        ranked.sort_by(|a, b| b.1.cmp(a.1).then_with(|| a.0.cmp(b.0)));
        if ranked.len() >= 2 && ranked[0].1 == ranked[1].1 {
            return Err(ImportErrorPayload {
                message: "Filière ambiguë : plusieurs filières à égalité.".to_string(),
                details: Some(json!({ "repartition": compteur })),
            });
        }
        ranked[0].0.clone()
    };

    let hors: Vec<Event> = events
        .iter()
        .filter(|ev| !ev.filieres.contains(&filiere))
        .cloned()
        .collect();
    if hors.len() > tolerance {
        let preview: Vec<Value> = hors
            .iter()
            .take(50)
            .map(|e| {
                json!({
                    "uid": e.uid,
                    "resume": e.resume,
                    "debut": e.debut,
                    "groupes": e.groupes.iter().map(|g| &g.nom).collect::<Vec<_>>(),
                })
            })
            .collect();
        return Err(ImportErrorPayload {
            message: format!(
                "{} événement(s) sur {} ne concernent pas la filière « {} » (tolérance : {}).",
                hors.len(),
                events.len(),
                filiere,
                tolerance
            ),
            details: Some(json!({
                "repartition_filieres": compteur,
                "evenements_hors_filiere": preview,
            })),
        });
    }
    Ok((filiere, hors))
}

pub fn analyser(
    text: &str,
    refs: &Refs,
    filiere_attendue: Option<&str>,
    tolerance: usize,
) -> Result<AnalyserResult, ImportErrorPayload> {
    let raw = valider_ics(text)?;
    let known_rooms: HashSet<String> = refs
        .salles
        .iter()
        .map(|r| {
            let nom = ROOM_RE
                .captures(r)
                .map(|c| c["nom"].to_string())
                .unwrap_or_else(|| r.clone());
            norm(&nom)
        })
        .collect();

    let mut events = Vec::with_capacity(raw.len());
    for e in &raw {
        let ev = convert_event(e, refs, &known_rooms).map_err(|msg| ImportErrorPayload {
            message: msg,
            details: None,
        })?;
        events.push(ev);
    }
    events.sort_by(|a, b| a.debut_utc.cmp(&b.debut_utc));
    let (filiere, hors) = detecter_filiere(&events, filiere_attendue, tolerance)?;
    Ok(AnalyserResult {
        raw,
        events,
        filiere,
        hors,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_unfold_and_unescape() {
        assert_eq!(unfold("A\r\n B\n\tC"), "ABC");
        assert_eq!(unescape(r"a\,b\;c\\d\ne\Nf"), "a,b;c\\d\ne\nf");
    }

    #[test]
    fn test_norm_and_decode_uid() {
        assert_eq!(norm("  VIGNAND   SYLVIE (provisoire) "), "vignand sylvie");
        assert_eq!(
            decode_uid("ADE605361766f6965323032362d323032372d31323735392d302d35"),
            (Some(12759), Some([0, 5]))
        );
        assert_eq!(decode_uid("CUSTOM"), (None, None));
    }

    #[test]
    fn test_parse_rooms() {
        let known = HashSet::from([norm("A-B120")]);
        let rooms = parse_rooms(r"A-B120 (150pl.),Distanciel\, Teams", &known);
        assert_eq!(rooms.len(), 2);
        assert_eq!(rooms[0].nom, "A-B120");
        assert_eq!(rooms[0].capacite, Some(150));
        assert!(rooms[0].connue);
        assert_eq!(rooms[1].nom, "Distanciel, Teams");
        assert!(rooms[1].distanciel);
    }
}
