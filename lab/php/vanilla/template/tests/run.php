<?php

declare(strict_types=1);

require_once __DIR__ . '/../index.php';

$payloadJson = json_encode(['login' => 'jdupont', 'id' => 42, 'project' => 'mes-absences']);
$b64 = rtrim(strtr(base64_encode((string)$payloadJson), '+/', '-_'), '=');
$decoded = decodeProjectTokenPayload("hdr.{$b64}.sig");
if ($decoded === null || $decoded['id'] !== 42) {
    fwrite(STDERR, "Échec du décodage de X-Project-Token.\n");
    exit(1);
}

$html = renderAbsencesPage(
    [['code_module' => 'INFO301', 'schedule' => '2026-10-01T08:00']],
    'jdupont'
);
if (strpos($html, 'INFO301') === false || strpos($html, 'jdupont') === false) {
    fwrite(STDERR, "Le rendu HTML des absences est incomplet.\n");
    exit(1);
}

echo "OK\n";
