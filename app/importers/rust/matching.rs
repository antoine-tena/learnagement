use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Lesson {
    pub type_cours: Option<String>,
    pub debut: Option<String>,
    pub duree_minutes: Option<i64>,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct TimeSummary {
    pub cm: f64,
    pub td: f64,
    pub tp: f64,
    pub contact_total: f64,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct ProfMatchingResult {
    pub prof_prenom: String,
    pub prof_nom: String,
    pub maquette_code: String,
    pub maquette_titre: String,
    pub heures_maquette: Value,
    pub heures_prof: HashMap<String, f64>,
}

pub fn adjust_name_module(name_module: &str) -> Option<String> {
    if name_module.ends_with("_IDU") {
        Some(name_module.replace("_IDU", ""))
    } else if name_module.ends_with("_PACY") {
        Some(name_module.replace("_PACY", ""))
    } else {
        None
    }
}

pub fn get_lessons(edt_json_str: &str, name_maq: &str) -> Result<Vec<Lesson>, String> {
    let adjusted = adjust_name_module(name_maq);
    let edt: Value =
        serde_json::from_str(edt_json_str).map_err(|e| format!("JSON EDT invalide: {e}"))?;
    let mut lessons = Vec::new();
    if let Some(events) = edt.get("evenements").and_then(Value::as_array) {
        for ev in events {
            let code = ev.get("code_matiere").and_then(Value::as_str);
            if code == adjusted.as_deref() {
                lessons.push(Lesson {
                    type_cours: ev
                        .get("type_cours")
                        .and_then(Value::as_str)
                        .map(str::to_string),
                    debut: ev.get("debut").and_then(Value::as_str).map(str::to_string),
                    duree_minutes: ev.get("duree_minutes").and_then(Value::as_i64),
                });
            }
        }
    }
    Ok(lessons)
}

pub fn get_maquette_direct(
    maquette_json_str: &str,
    name_maq: &str,
) -> Result<Option<Value>, String> {
    let maquette: Value = serde_json::from_str(maquette_json_str)
        .map_err(|e| format!("JSON maquette invalide: {e}"))?;
    let Some(parcours) = maquette.get("parcours").and_then(Value::as_array) else {
        return Ok(None);
    };
    for p in parcours {
        let Some(semestres) = p.get("semestres").and_then(Value::as_array) else {
            continue;
        };
        for s in semestres {
            let Some(ues) = s.get("ue").and_then(Value::as_array) else {
                continue;
            };
            for ue in ues {
                let Some(modules) = ue.get("modules").and_then(Value::as_array) else {
                    continue;
                };
                for m in modules {
                    let is_mod = m.get("type").and_then(Value::as_str) == Some("module");
                    let code_ok = m.get("code").and_then(Value::as_str) == Some(name_maq);
                    if is_mod && code_ok {
                        return Ok(Some(
                            m.get("heures")
                                .cloned()
                                .unwrap_or_else(|| Value::Object(Default::default())),
                        ));
                    }
                }
            }
        }
    }
    Ok(None)
}

pub fn get_maquette_compiled(h_json_str: &str, name_maq: &str) -> Result<Option<Value>, String> {
    let maquette: Value =
        serde_json::from_str(h_json_str).map_err(|e| format!("JSON h_maquette invalide: {e}"))?;
    let Some(items) = maquette.as_array() else {
        return Ok(None);
    };
    for module in items {
        if module.get("module").and_then(Value::as_str) == Some(name_maq) {
            return Ok(module.get("heures").cloned());
        }
    }
    Ok(None)
}

pub fn get_time_lessons(lessons: &[Lesson]) -> TimeSummary {
    let mut cm = 0.0_f64;
    let mut td = 0.0_f64;
    let mut tp = 0.0_f64;
    let mut contact_total = 0.0_f64;

    for lesson in lessons {
        let mins = lesson.duree_minutes.unwrap_or(0) as f64;
        match lesson.type_cours.as_deref() {
            Some("CM") => cm += mins,
            Some("TD") => td += mins,
            Some("TP") => tp += mins,
            _ => {}
        }
        contact_total += mins;
    }

    TimeSummary {
        cm: cm / 60.0,
        td: td / 60.0,
        tp: tp / 60.0,
        contact_total: contact_total / 60.0,
    }
}

fn find_maquette_module<'a>(maquette: &'a Value, code: &str) -> Option<&'a Value> {
    for p in maquette.get("parcours")?.as_array()? {
        for s in p.get("semestres")?.as_array()? {
            for ue in s.get("ue")?.as_array()? {
                for m in ue.get("modules")?.as_array()? {
                    if m.get("code").and_then(Value::as_str) == Some(code) {
                        return Some(m);
                    }
                }
            }
        }
    }
    None
}

fn value_as_f64(v: &Value) -> f64 {
    match v {
        Value::Number(n) => n.as_f64().unwrap_or(0.0),
        Value::String(s) => s.parse::<f64>().unwrap_or(0.0),
        _ => 0.0,
    }
}

pub fn compute_prof_hours(
    export_json_str: &str,
    maquette_json_str: &str,
    prof_id: &str,
    db_module_code: &str,
    maquette_module_code: &str,
) -> Result<ProfMatchingResult, String> {
    let export: Vec<Value> =
        serde_json::from_str(export_json_str).map_err(|e| format!("JSON export invalide: {e}"))?;
    let maquette: Value = serde_json::from_str(maquette_json_str)
        .map_err(|e| format!("JSON maquette invalide: {e}"))?;

    let mut tables: HashMap<String, Vec<Value>> = HashMap::new();
    for table in export {
        if table.get("type").and_then(Value::as_str) == Some("table")
            && let (Some(name), Some(data)) = (
                table.get("name").and_then(Value::as_str),
                table.get("data").and_then(Value::as_array),
            )
        {
            tables.insert(name.to_string(), data.clone());
        }
    }

    let prof = tables
        .get("LNM_enseignant")
        .and_then(|rows| {
            rows.iter()
                .find(|r| r.get("id_enseignant").and_then(Value::as_str) == Some(prof_id))
        })
        .ok_or_else(|| "Professeur ou module introuvable dans les fichiers JSON.".to_string())?;

    let db_module = tables
        .get("MAQUETTE_module")
        .and_then(|rows| {
            rows.iter()
                .find(|r| r.get("code_module").and_then(Value::as_str) == Some(db_module_code))
        })
        .ok_or_else(|| "Professeur ou module introuvable dans les fichiers JSON.".to_string())?;

    let maquette_module = find_maquette_module(&maquette, maquette_module_code)
        .ok_or_else(|| "Professeur ou module introuvable dans les fichiers JSON.".to_string())?;

    let code_base = db_module
        .get("code_module")
        .and_then(Value::as_str)
        .unwrap_or("")
        .trim()
        .to_uppercase();
    let code_maquette = maquette_module
        .get("code")
        .and_then(Value::as_str)
        .unwrap_or("")
        .trim()
        .to_uppercase();
    if code_maquette != code_base && !code_maquette.starts_with(&format!("{code_base}_")) {
        return Err(format!(
            "Les codes ne correspondent pas : {code_base} / {code_maquette}"
        ));
    }

    let sequences: HashMap<&str, &Value> = tables
        .get("MAQUETTE_module_sequence")
        .map(|rows| {
            rows.iter()
                .filter_map(|r| {
                    r.get("id_module_sequence")
                        .and_then(Value::as_str)
                        .map(|id| (id, r))
                })
                .collect()
        })
        .unwrap_or_default();

    let sequencages: HashMap<&str, &Value> = tables
        .get("MAQUETTE_module_sequencage")
        .map(|rows| {
            rows.iter()
                .filter_map(|r| {
                    r.get("id_module_sequencage")
                        .and_then(Value::as_str)
                        .map(|id| (id, r))
                })
                .collect()
        })
        .unwrap_or_default();

    let types_seance: HashMap<&str, &str> = tables
        .get("LNM_seance_type")
        .map(|rows| {
            rows.iter()
                .filter_map(|r| {
                    Some((r.get("id_seance_type")?.as_str()?, r.get("type")?.as_str()?))
                })
                .collect()
        })
        .unwrap_or_default();

    let db_mod_id = db_module.get("id_module").and_then(Value::as_str);
    let mut heures_prof: HashMap<String, f64> = HashMap::from([
        ("CM".to_string(), 0.0),
        ("TD".to_string(), 0.0),
        ("TP".to_string(), 0.0),
    ]);

    if let Some(sessions) = tables.get("CLASS_session") {
        for session in sessions {
            if session.get("id_enseignant").and_then(Value::as_str) != Some(prof_id) {
                continue;
            }
            let Some(seq_id) = session.get("id_module_sequence").and_then(Value::as_str) else {
                continue;
            };
            let Some(seq) = sequences.get(seq_id) else {
                continue;
            };
            let Some(seqg_id) = seq.get("id_module_sequencage").and_then(Value::as_str) else {
                continue;
            };
            let Some(seqg) = sequencages.get(seqg_id) else {
                continue;
            };
            if seqg.get("id_module").and_then(Value::as_str) != db_mod_id {
                continue;
            }
            if let Some(type_id) = seqg.get("id_seance_type").and_then(Value::as_str)
                && let Some(&tc) = types_seance.get(type_id)
                && let Some(entry) = heures_prof.get_mut(tc)
                && let Some(duree) = seqg.get("duree_h")
            {
                *entry += value_as_f64(duree);
            }
        }
    }

    Ok(ProfMatchingResult {
        prof_prenom: prof
            .get("prenom")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string(),
        prof_nom: prof
            .get("nom")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string(),
        maquette_code: maquette_module
            .get("code")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string(),
        maquette_titre: maquette_module
            .get("titre")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string(),
        heures_maquette: maquette_module
            .get("heures")
            .cloned()
            .unwrap_or_else(|| Value::Object(Default::default())),
        heures_prof,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_adjust_name_module() {
        assert_eq!(
            adjust_name_module("INFO732_IDU"),
            Some("INFO732".to_string())
        );
        assert_eq!(
            adjust_name_module("MATH501_PACY"),
            Some("MATH501".to_string())
        );
        assert_eq!(adjust_name_module("OTHER"), None);
    }

    #[test]
    fn test_get_time_lessons() {
        let lessons = vec![
            Lesson {
                type_cours: Some("CM".to_string()),
                debut: None,
                duree_minutes: Some(90),
            },
            Lesson {
                type_cours: Some("TD".to_string()),
                debut: None,
                duree_minutes: Some(120),
            },
            Lesson {
                type_cours: Some("TP".to_string()),
                debut: None,
                duree_minutes: Some(120),
            },
        ];
        assert_eq!(
            get_time_lessons(&lessons),
            TimeSummary {
                cm: 1.5,
                td: 2.0,
                tp: 2.0,
                contact_total: 5.5,
            }
        );
    }
}
