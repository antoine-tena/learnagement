<?php
// Fausse API des stages pour `php -S`, avec des personnes fictives. La création d'un stage n'est
// acceptée que si le code postal arrive jusqu'ici : un autre code la fait échouer. Une date de début
// déjà prise est refusée comme par l'API (409).
const ACCEPTED_POSTCODE = '00000';
const TAKEN_START_DATE = '2026-04-01';

header('Content-Type: application/json');
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if ($_SERVER['REQUEST_METHOD'] === 'POST' && preg_match('#^/etudiants/\d+/stage$#', $path)) {
    $payload = json_decode((string) file_get_contents('php://input'), true);
    $status = ($payload['codePostal'] ?? null) === ACCEPTED_POSTCODE ? 200 : 500;
    http_response_code(($payload['date_debut'] ?? null) === TAKEN_START_DATE ? 409 : $status);
    echo '{}';
    return;
}

$student = ['id_etudiant' => 7, 'nom' => 'Énard', 'prenom' => 'Élodie'];
$answers = [
    '/etudiants/stage_assignable' => [$student + ['filiere' => 'IDU', 'annee' => 4]],
    '/filieres/stages' => [[
        'id_etudiant' => 7, 'student_fullname' => 'élodie énard', 'mail' => 'ee@example.invalid',
        'filiere' => 'IDU', 'status' => 'no-internship', 'entreprise' => null,
        'id_enseignant' => null, 'teacher_fullname' => null,
    ]],
    '/etudiants/1' => [$student + ['nom_filiere' => 'IDU', 'nom_statut' => 'FISE']],
];
echo json_encode($answers[$path] ?? []);
