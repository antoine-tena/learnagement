<?php
// Fausse API pour `php -S` : chaque texte qui viendrait de la base porte du HTML et des guillemets.
// Les nombres et les dates gardent leur forme, la page les calcule.
const HOSTILE_VALUE = '<b>test</b>"\'';

$person = ['nom' => HOSTILE_VALUE, 'prenom' => HOSTILE_VALUE, 'mail' => HOSTILE_VALUE];
$period = ['date_debut' => '2026-03-02', 'date_fin' => '2026-08-28'];
$stage = $period + [
    'id_etudiant' => HOSTILE_VALUE, 'id_stage' => HOSTILE_VALUE, 'id_enseignant' => HOSTILE_VALUE,
    'student_fullname' => HOSTILE_VALUE, 'mail' => HOSTILE_VALUE, 'filiere' => HOSTILE_VALUE,
    'status' => 'completed', 'entreprise' => HOSTILE_VALUE, 'nature' => HOSTILE_VALUE,
    'intitule' => HOSTILE_VALUE, 'description' => HOSTILE_VALUE, 'adresse' => HOSTILE_VALUE,
    'code_postal' => HOSTILE_VALUE, 'ville' => HOSTILE_VALUE, 'pays' => HOSTILE_VALUE,
    'teacher_fullname' => HOSTILE_VALUE, 'teacher_mail' => HOSTILE_VALUE,
];
$dependency = [];
foreach (['prv', 'nxt'] as $side) {
    foreach (['nom', 'code_module', 'discipline', 'type'] as $field) {
        $dependency["{$side}_{$field}"] = HOSTILE_VALUE;
    }
    $dependency["{$side}_semestre"] = 'S5';
    $dependency["{$side}_duree_h"] = 10;
}

$answers = [
    '#^/enseignants$#' => [$person + ['id_enseignant' => HOSTILE_VALUE, 'statut' => HOSTILE_VALUE]],
    '#^/etudiants$#' => [$person + ['promo' => HOSTILE_VALUE]],
    '#^/etudiants/stage_assignable$#' => [$person + [
        'id_etudiant' => HOSTILE_VALUE, 'filiere' => HOSTILE_VALUE, 'annee' => HOSTILE_VALUE,
    ]],
    '#^/etudiants/\d+$#' => [$person + ['nom_filiere' => HOSTILE_VALUE, 'nom_statut' => HOSTILE_VALUE]],
    '#/polypoints$#' => [[
        'intitule' => HOSTILE_VALUE, 'tache' => HOSTILE_VALUE, 'nb_point' => 2,
        'annee_universitaire' => HOSTILE_VALUE,
    ]],
    '#^/etudiants/\d+/stages$#' => [$stage],
    '#/rendus$#' => [[
        'id' => HOSTILE_VALUE, 'description' => HOSTILE_VALUE, 'date' => HOSTILE_VALUE,
        'promo' => HOSTILE_VALUE,
    ]],
    '#^/filieres/stages$#' => [$stage, ['status' => 'no-internship', 'entreprise' => null] + $stage],
    '#^/modules/gantt/#' => [$dependency],
    '#^/disciplines$#' => [['id_discipline' => HOSTILE_VALUE, 'nom' => HOSTILE_VALUE]],
    '#/calendars$#' => [['id_calendar' => HOSTILE_VALUE]],
];

header('Content-Type: application/json');
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
foreach ($answers as $pattern => $answer) {
    if (preg_match($pattern, $path)) {
        echo json_encode($answer);
        return;
    }
}
echo '[]';
