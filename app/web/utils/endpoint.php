<?php
require_once("./config.php");
require_once(__DIR__ . "/apiProxy.php");

//ToDo Deprecated dependent functions must refactored before remove
function get_python_backend_url($endpoint) {
    return $endpoint;
}

function get_endpoint($url, $token, $data = null) {
    return python_endpoint("GET", $url, $data, $token);
}

function patch_endpoint($url, $data, $token) {
    return python_endpoint("PATCH", $url, $data, $token);
}

function post_endpoint($url, $data, $token) {
    return python_endpoint("POST", $url, $data, $token);
}

function delete_endpoint($url, $token) {
    return python_endpoint("DELETE", $url, null, $token);
}

function python_endpoint($method, $path, $data, $token) {
    getLogger()->info("methode: " . $method . ", url: " . $path);

    $contentType = ($method === "GET" || $method === "DELETE")
        ? "application/x-www-form-urlencoded"
        : "application/json";


    if ($method === "GET" && $data) {
        $path .= "?" . http_build_query($data);
    }

    $body = null;
    if (($method === "POST" || $method === "PATCH") && $data) {
        $body = json_encode($data);
    }

    $result = forwardToBackend($path, $method, $body, $contentType, ["Authorization: Bearer $token"]);

    if ($result['status'] === 0) {
        getLogger()->error("Connection error: " . $result['error']);
        throw new Exception("Connection error: " . $result['error']);
    }

    $status = $result['status'];

    if ($status == 401) {
        getLogger()->error("Invalid or expired token");
        throw new Exception("Invalid or expired token");
    }

    if ($status == 403) {
        // Pas d'exception : une page sans droit reçoit aucune donnée.
        getLogger()->error("Access denied - missing required role");
        return [];
    }

    if ($status >= 400) {
        throw new Exception("HTTP error: " . $status);
    }

    if ($result['body'] == "[]") {
        return [];
    }

    $decoded = json_decode($result['body'], true);
    if ($decoded === null) {
        getLogger()->error("JSON parsing error");
        return [];
    }

    return $decoded;
}


function cas_endpoint($method, $path, $data = null) {
    $casToken = getenv("CAS_SERVICE_TOKEN");

    if ($method === "GET" && $data) {
        $path .= "?" . http_build_query($data);
    }

    $body = null;
    if ($method === "POST" && $data) {
        $body = json_encode($data);
    }

    $result = forwardToBackend($path, $method, $body, 'application/json', ["X-Cas-Token: $casToken"]);

    if ($result['status'] === 0) {
        getLogger()->error("Connection error: " . $result['error']);
        return null;
    }

    if ($result['status'] === 404) return null;
    if ($result['status'] >= 400) return null;

    return json_decode($result['body'], true);
}


function get_enseignants($token) {
    $url = get_python_backend_url("enseignants/");
    return get_endpoint($url, $token);
}

function get_etudiants($token) {
    $url = get_python_backend_url("etudiants/");
    return get_endpoint($url, $token);
}

/**
 * Étudiants auxquels l'utilisateur connecté peut affecter un stage
 * (périmètre de ses responsabilités « stage » : filière, année).
 */
function get_etudiants_stage_assignable($token) {
    $url = get_python_backend_url("etudiants/stage_assignable");
    return get_endpoint($url, $token);
}
function get_etudiant($token, $id_etudiant) {
    $url = get_python_backend_url("etudiants/". $id_etudiant);
    return get_endpoint($url, $token);
}

function get_polypoints($token, $id_etudiant){
    $url = get_python_backend_url("etudiants/". $id_etudiant . "/polypoints/");
    return get_endpoint($url, $token);
}

function get_rendus_enseignant($token, $id_enseignant) {
    $url = get_python_backend_url("enseignants/" . $id_enseignant . "/rendus");
    return get_endpoint($url, $token);
}

function get_rendus_etudiant($token, $id_etudiant){
    $url = get_python_backend_url("etudiants/". $id_etudiant . "/rendus/");
    return get_endpoint($url, $token);
}

function get_stages($token){
    $url = get_python_backend_url("etudiants/stages");
    return get_endpoint($url, $token);
}

function get_stages2($token){
    $url = get_python_backend_url("filieres/stages");
    return get_endpoint($url, $token);
}
function get_filieres($token) {
    $url = get_python_backend_url("filieres");
    return get_endpoint($url, $token);
}

function get_statuts($token) {
    $url = get_python_backend_url("statuts");
    return get_endpoint($url, $token);
}

function get_promos($token) {
    $url = get_python_backend_url("promos");
    return get_endpoint($url, $token);
}

function get_groupe_types($token) {
    $url = get_python_backend_url("groupe_types");
    return get_endpoint($url, $token);
}

function get_seance_types($token) {
    $url = get_python_backend_url("seance_types");
    return get_endpoint($url, $token);
}

function get_modules_responsables($token) {
    $url = get_python_backend_url("modules/responsables");
    return get_endpoint($url, $token);
}

function get_modules_intervenants($token) {
    $url = get_python_backend_url("modules/intervenants");
    return get_endpoint($url, $token);
}

function get_modules_responsable_by_id($id_responsable, $token) {
    $url = get_python_backend_url("modules/responsables/" . $id_responsable);
    return get_endpoint($url, $token);
}

function get_modules_etudiant($id_etudiant, $token) {
    $url = get_python_backend_url("modules/etudiants/" . $id_etudiant );
    return get_endpoint($url, $token);
}

function get_modules_intervenant_by_id($id_intervenant, $token) {
    $url = get_python_backend_url("modules/intervenants/" . $id_intervenant);
    return get_endpoint($url, $token);
}


function get_modules_m2c3($id_filiere, $id_statut, $token) {
    $url = get_python_backend_url("m2c3");
    $data = [
        "id_filiere" => $id_filiere,
        "id_statut" => $id_statut
    ];
    return get_endpoint($url, $token, $data);
}

function get_data_gantt($id_responsable, $token) {
    $url = get_python_backend_url("modules/gantt/" . $id_responsable);
    return get_endpoint($url, $token);
}

function get_data_gantt_etudiant($id_etudiant, $token) {
    $url = get_python_backend_url("modules/gantt/etudiant/" . $id_etudiant);
    return get_endpoint($url, $token);
}

function get_module_dependencies($id_module, $token) {
    $url = get_python_backend_url("modules/".$id_module."/dependencies");
    return get_endpoint($url, $token);
}

function get_disciplines($token) {
    $url = get_python_backend_url("disciplines");
    return get_endpoint($url, $token);
}

function post_module($data, $token) {
    $url = get_python_backend_url("modules");
    return post_endpoint($url, $data, $token);
}

function get_stages_etudiant($token, $id_etudiant) {
    $url = get_python_backend_url("etudiants/" . $id_etudiant . "/stages");
    return get_endpoint($url, $token);
}

function get_calendars($token, $id) {
    $url = get_python_backend_url("user/" . $id . "/calendars");
    return get_endpoint($url, $token);
}

function post_calendar($token, $id, $url_name, $url_calendar) {
    $url = get_python_backend_url("user/" . $id . "/calendars");
    $data = [
        "url_name" => $url_name,
        "url" => $url_calendar
    ];
    return post_endpoint($url, $data, $token);
}

function patch_calendar($token, $id, $id_calendar, $url_name, $url_calendar) {
    $url = get_python_backend_url("user/" . $id . "/calendars/" . $id_calendar);
    $data = [
        "url_name" => $url_name,
        "url" => $url_calendar
    ];
    return patch_endpoint($url, $data, $token);
}

function post_stage($token, $entreprise, $sujet, $mission, $adresse, $ville, $codePostal, $pays, $start_date, $end_date, $nature, $id_etudiant, $id_enseignant) {
    $url = get_python_backend_url("etudiants/" . $id_etudiant . "/stage");
    $data = [
        "entreprise" => $entreprise,
        "intitule" => $sujet,
        "description" => $mission,
        "adresse" => $adresse,
        "ville" => $ville,
        "codePostal" => $codePostal,
        "pays" => $pays,
        "date_debut" => $start_date,
        "date_fin" => $end_date,
        "nature" => $nature,
        "id_etudiant" => $id_etudiant,
        "id_enseignant" => $id_enseignant
    ];
    return post_endpoint($url, $data, $token);
}

function patch_stage($token, $id_stage, $entreprise, $sujet, $mission, $adresse, $ville, $codePostal, $pays, $start_date, $end_date, $nature, $id_etudiant, $id_enseignant) {
    $url = get_python_backend_url("etudiants/" . $id_etudiant . "/stages/" . $id_stage);
    $data = [
        "entreprise" => $entreprise,
        "intitule" => $sujet,
        "description" => $mission,
        "adresse" => $adresse,
        "ville" => $ville,
        "codePostal" => $codePostal,
        "pays" => $pays,
        "date_debut" => $start_date,
        "date_fin" => $end_date,
        "nature" => $nature,
        "id_enseignant" => $id_enseignant
    ];
    return patch_endpoint($url, $data, $token);
}
