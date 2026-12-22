<?php

function ipInCidr(string $ip, string $cidr): bool
{
    if (strpos($cidr, '/') === false) {
        return $ip === $cidr;
    }
    [$subnet, $bits] = explode('/', $cidr, 2);
    $ipBin  = @inet_pton($ip);
    $subBin = @inet_pton($subnet);
    if ($ipBin === false || $subBin === false || strlen($ipBin) !== strlen($subBin)) {
        return false;
    }
    $bits  = (int)$bits;
    $bytes = intdiv($bits, 8);
    $rem   = $bits % 8;
    if ($bytes > 0 && substr($ipBin, 0, $bytes) !== substr($subBin, 0, $bytes)) {
        return false;
    }
    if ($rem > 0) {
        $mask = (0xFF << (8 - $rem)) & 0xFF;
        if ((ord($ipBin[$bytes]) & $mask) !== (ord($subBin[$bytes]) & $mask)) {
            return false;
        }
    }
    return true;
}

/** Vrai si la connexion vient d'un proxy de TRUSTED_PROXY_IPS. */
function isFromTrustedProxy(string $remote): bool
{
    $trusted = array_filter(array_map('trim', explode(',', getenv('TRUSTED_PROXY_IPS') ?: '')));
    foreach ($trusted as $cidr) {
        if (ipInCidr($remote, $cidr)) {
            return true;
        }
    }
    return false;
}

/**
 * Vrai si le navigateur est en https : avec le web lui-même, ou avec le proxy de confiance
 * (Traefik) qui termine le TLS devant lui et le dit par X-Forwarded-Proto.
 */
function isHttpsRequest(): bool
{
    if (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') {
        return true;
    }
    return isFromTrustedProxy($_SERVER['REMOTE_ADDR'] ?? '')
        && strtolower($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
}
