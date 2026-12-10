<?php

require_once __DIR__ . '/apiProxy.php';

function isOidcEnabled(): bool
{
    $val = strtolower(trim((string) getenv('OIDC_ENABLED')));
    return in_array($val, ['1', 'true', 'yes', 'on'], true);
}

function oidcIssuer(): string
{
    return rtrim((string) getenv('OIDC_ISSUER'), '/');
}

function oidcInternalUrl(): string
{
    $internal = rtrim((string) getenv('OIDC_INTERNAL_URL'), '/');
    return $internal !== '' ? $internal : oidcIssuer();
}

function oidcAuthorizationUrl(string $state): string
{
    $params = http_build_query([
        'client_id' => (string) getenv('OIDC_CLIENT_ID'),
        'redirect_uri' => (string) getenv('OIDC_REDIRECT_URI'),
        'response_type' => 'code',
        'scope' => 'openid profile email',
        'state' => $state,
    ]);
    return oidcIssuer() . '/protocol/openid-connect/auth?' . $params;
}

function oidcExchangeCode(string $code): ?array
{
    $tokenUrl = oidcInternalUrl() . '/protocol/openid-connect/token';
    $body = http_build_query([
        'grant_type' => 'authorization_code',
        'code' => $code,
        'redirect_uri' => (string) getenv('OIDC_REDIRECT_URI'),
        'client_id' => (string) getenv('OIDC_CLIENT_ID'),
        'client_secret' => (string) getenv('OIDC_CLIENT_SECRET'),
    ]);

    $ch = curl_init($tokenUrl);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $body,
        CURLOPT_HTTPHEADER => ['Content-Type: application/x-www-form-urlencoded'],
        CURLOPT_TIMEOUT => 15,
    ]);
    $response = curl_exec($ch);
    $status = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);

    if ($response === false || $status >= 400) {
        return null;
    }

    $decoded = json_decode((string) $response, true);
    return is_array($decoded) ? $decoded : null;
}

function oidcBackendLogin(string $idToken): ?array
{
    $result = forwardToBackend(
        path: 'token-oidc',
        method: 'POST',
        body: json_encode(['id_token' => $idToken]),
        contentType: 'application/json'
    );

    if ($result['status'] !== 200) {
        return null;
    }

    $decoded = json_decode($result['body'], true);
    return is_array($decoded) ? $decoded : null;
}

function oidcLogoutUrl(?string $idTokenHint, string $postLogoutRedirectUri): string
{
    $query = [
        'post_logout_redirect_uri' => $postLogoutRedirectUri,
        'client_id' => (string) getenv('OIDC_CLIENT_ID'),
    ];
    if ($idTokenHint !== null && $idTokenHint !== '') {
        $query['id_token_hint'] = $idTokenHint;
    }
    return oidcIssuer() . '/protocol/openid-connect/logout?' . http_build_query($query);
}
