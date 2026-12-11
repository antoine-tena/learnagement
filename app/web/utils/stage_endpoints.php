<?php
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
