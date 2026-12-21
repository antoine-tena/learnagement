pub mod dates;
pub mod ical;
pub mod matching;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};
use std::collections::HashSet;

#[pyfunction]
fn unfold(text: &str) -> String {
    ical::unfold(text)
}

#[pyfunction]
fn unescape(s: &str) -> String {
    ical::unescape(s)
}

#[pyfunction]
fn norm(s: &str) -> String {
    ical::norm(s)
}

#[pyfunction]
fn decode_uid(uid: Option<&str>) -> (Option<i64>, Option<Vec<i64>>) {
    match uid {
        Some(u) => {
            let (id, idx) = ical::decode_uid(u);
            (id, idx.map(|arr| arr.to_vec()))
        }
        None => (None, None),
    }
}

#[pyfunction]
fn parse_vevents(py: Python<'_>, text: &str) -> PyResult<Py<PyList>> {
    let events = ical::parse_vevents(text);
    let list = PyList::empty(py);
    for ev in events {
        let d = PyDict::new(py);
        for (k, v) in ev {
            d.set_item(k, v)?;
        }
        list.append(d)?;
    }
    Ok(list.unbind())
}

#[pyfunction]
fn parse_rooms_json(raw_location: &str, known_rooms: HashSet<String>) -> PyResult<String> {
    let rooms = ical::parse_rooms(raw_location, &known_rooms);
    serde_json::to_string(&rooms).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
#[pyo3(signature = (name, filieres, statuts, connu=true))]
fn parse_group_json(
    name: &str,
    filieres: HashSet<String>,
    statuts: HashSet<String>,
    connu: bool,
) -> PyResult<String> {
    let group = ical::parse_group(name, &filieres, &statuts, connu);
    serde_json::to_string(&group).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn looks_like_group(item: &str, filieres: HashSet<String>) -> bool {
    ical::looks_like_group(item, &filieres)
}

#[pyfunction]
fn parse_description_json(raw: &str, refs_json: &str) -> PyResult<String> {
    let refs: ical::Refs =
        serde_json::from_str(refs_json).map_err(|e| PyValueError::new_err(e.to_string()))?;
    let desc = ical::parse_description(raw, &refs);
    serde_json::to_string(&desc).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn analyser_ics_json(
    text: &str,
    refs_json: &str,
    filiere_attendue: Option<&str>,
    tolerance: usize,
) -> PyResult<String> {
    let refs: ical::Refs =
        serde_json::from_str(refs_json).map_err(|e| PyValueError::new_err(e.to_string()))?;
    match ical::analyser(text, &refs, filiere_attendue, tolerance) {
        Ok(res) => serde_json::to_string(&res).map_err(|e| PyValueError::new_err(e.to_string())),
        Err(err) => {
            let payload = serde_json::to_string(&err)
                .unwrap_or_else(|_| format!(r#"{{"message":"{}"}}"#, err.message));
            Err(PyValueError::new_err(payload))
        }
    }
}

#[pyfunction]
fn valider_ics_json(text: &str) -> PyResult<String> {
    match ical::valider_ics(text) {
        Ok(raw) => serde_json::to_string(&raw).map_err(|e| PyValueError::new_err(e.to_string())),
        Err(err) => {
            let payload = serde_json::to_string(&err)
                .unwrap_or_else(|_| format!(r#"{{"message":"{}"}}"#, err.message));
            Err(PyValueError::new_err(payload))
        }
    }
}

#[pyfunction]
fn adjust_name_module(name_module: &str) -> Option<String> {
    matching::adjust_name_module(name_module)
}

#[pyfunction]
fn get_lessons_json(edt_json_str: &str, name_maq: &str) -> PyResult<String> {
    let lessons = matching::get_lessons(edt_json_str, name_maq).map_err(PyValueError::new_err)?;
    serde_json::to_string(&lessons).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn get_maquette_direct_json(maquette_json_str: &str, name_maq: &str) -> PyResult<String> {
    let res = matching::get_maquette_direct(maquette_json_str, name_maq)
        .map_err(PyValueError::new_err)?;
    serde_json::to_string(&res).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn get_maquette_compiled_json(h_json_str: &str, name_maq: &str) -> PyResult<String> {
    let res =
        matching::get_maquette_compiled(h_json_str, name_maq).map_err(PyValueError::new_err)?;
    serde_json::to_string(&res).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn get_time_lessons_json(lessons_json_str: &str) -> PyResult<String> {
    let lessons: Vec<matching::Lesson> =
        serde_json::from_str(lessons_json_str).map_err(|e| PyValueError::new_err(e.to_string()))?;
    let summary = matching::get_time_lessons(&lessons);
    serde_json::to_string(&summary).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyfunction]
fn compute_prof_hours_json(
    export_json_str: &str,
    maquette_json_str: &str,
    prof_id: &str,
    db_module_code: &str,
    maquette_module_code: &str,
) -> PyResult<String> {
    let res = matching::compute_prof_hours(
        export_json_str,
        maquette_json_str,
        prof_id,
        db_module_code,
        maquette_module_code,
    )
    .map_err(PyValueError::new_err)?;
    serde_json::to_string(&res).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pymodule]
fn _rust(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(unfold, m)?)?;
    m.add_function(wrap_pyfunction!(unescape, m)?)?;
    m.add_function(wrap_pyfunction!(norm, m)?)?;
    m.add_function(wrap_pyfunction!(decode_uid, m)?)?;
    m.add_function(wrap_pyfunction!(parse_vevents, m)?)?;
    m.add_function(wrap_pyfunction!(parse_rooms_json, m)?)?;
    m.add_function(wrap_pyfunction!(parse_group_json, m)?)?;
    m.add_function(wrap_pyfunction!(looks_like_group, m)?)?;
    m.add_function(wrap_pyfunction!(parse_description_json, m)?)?;
    m.add_function(wrap_pyfunction!(analyser_ics_json, m)?)?;
    m.add_function(wrap_pyfunction!(valider_ics_json, m)?)?;
    m.add_function(wrap_pyfunction!(adjust_name_module, m)?)?;
    m.add_function(wrap_pyfunction!(get_lessons_json, m)?)?;
    m.add_function(wrap_pyfunction!(get_maquette_direct_json, m)?)?;
    m.add_function(wrap_pyfunction!(get_maquette_compiled_json, m)?)?;
    m.add_function(wrap_pyfunction!(get_time_lessons_json, m)?)?;
    m.add_function(wrap_pyfunction!(compute_prof_hours_json, m)?)?;
    Ok(())
}
