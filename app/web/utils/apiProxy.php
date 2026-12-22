<?php

require_once __DIR__ . '/https.php';

/**
 * IP réelle du client.
 * X-Forwarded-For n'est lu que si la requête vient d'un proxy de confiance (TRUSTED_PROXY_IPS :
 * Traefik) ; sinon, seule l'adresse de la connexion compte.
 */
function getClientIp(): string
{
    $remote = $_SERVER['REMOTE_ADDR'] ?? '0.0.0.0';

    if (isFromTrustedProxy($remote) && !empty($_SERVER['HTTP_X_FORWARDED_FOR'])) {
        $parts     = array_map('trim', explode(',', $_SERVER['HTTP_X_FORWARDED_FOR']));
        $candidate = end($parts); // ajouté par Traefik, non forgeable par le client
        if (filter_var($candidate, FILTER_VALIDATE_IP)) {
            return $candidate;
        }
    }
    return $remote;
}

function forwardToBackend(
    string $path,
    string $method,
    ?string $body,
    string $contentType = 'application/json',
    array $extraHeaders = [],
    array $query = []
): array {
    $backendUrl = getenv('INSTANCE_PROTOCOL') . '://' . getenv('BACKEND_PYTHON_DOCKER_URL')
        . ':' . getenv('BACKEND_PYTHON_DOCKER_PORT') . '/' . ltrim(rtrim($path,'/'), '/');

    if (!empty($query)) {
        $backendUrl .= '?' . http_build_query($query);
    }

    getLogger()->info("Forwarding to backend: " . $method . " " . strtok($backendUrl, '?'));

    // L'adresse du client, posée ici et jamais reprise telle quelle de sa requête, et le secret
    // partagé qui la fait croire à l'API : elle compte sa limite de débit par client réel.
    $headers = array_merge(
        [
            "Content-Type: " . $contentType,
            "X-Client-IP: " . getClientIp(),
            "X-Internal-Token: " . getenv('INTERNAL_PROXY_SECRET'),
        ],
        $extraHeaders
    );

    $ch = curl_init($backendUrl);
    curl_setopt_array($ch, [
        CURLOPT_CUSTOMREQUEST => $method,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_TIMEOUT => 30,
        CURLOPT_HTTPHEADER => $headers,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_SSL_VERIFYPEER => true,
        CURLOPT_CAINFO => rtrim(getenv('DOCKER_SSL_INTERNAL_DIR'), '/') . '/cert.pem',
    ]);

    if (in_array($method, ['POST', 'PUT', 'PATCH'], true) && $body !== null && $body !== '') {
        curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    }

    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $curlError = curl_error($ch);
    unset($ch);

    if ($response === false) {
        getLogger()->error("Forwarding to backend error: " . $curlError);
        return ['status' => 0, 'body' => null, 'error' => $curlError];
    }

    return ['status' => $httpCode, 'body' => $response, 'error' => null];
}
