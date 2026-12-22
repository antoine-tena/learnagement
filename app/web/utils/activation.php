<?php

// Activation d'un compte par son lien (/activateAccount, paramètre token) : le jeton quitte l'adresse dès
// l'ouverture pour un cookie que seule cette page reçoit, et l'API juge le mot de passe.

require_once __DIR__ . '/apiProxy.php';
require_once __DIR__ . '/i18n.php';

const ACTIVATION_PATH = '/activateAccount';
const ACTIVATION_COOKIE_NAME = 'lnm_activation';
const ACTIVATION_COOKIE_TTL_SECONDS = 3600;
const ACTIVATION_TOKEN_PATTERN = '/^[A-Za-z0-9_-]{1,100}$/';

/**
 * SameSite=Lax : le lien vient d'un autre site (messagerie), et un cookie Strict ne suivrait pas
 * la redirection. Un formulaire envoyé d'un autre site ne l'emporte pas pour autant.
 */
function setActivationCookie(string $token, int $expires): void
{
    setcookie(ACTIVATION_COOKIE_NAME, $token, [
        'expires' => $expires,
        'path' => ACTIVATION_PATH,
        'secure' => _isHttpsRequest(),
        'httponly' => true,
        'samesite' => 'Lax',
    ]);
}

/** Un jeton mal formé efface le précédent : la page redemande le lien. */
function rememberActivationToken(mixed $token): void
{
    $isValid = is_string($token) && preg_match(ACTIVATION_TOKEN_PATTERN, $token) === 1;
    setActivationCookie($isValid ? $token : '', $isValid ? time() + ACTIVATION_COOKIE_TTL_SECONDS : 1);
}

function activationToken(): string
{
    $token = $_COOKIE[ACTIVATION_COOKIE_NAME] ?? '';
    return is_string($token) && preg_match(ACTIVATION_TOKEN_PATTERN, $token) === 1 ? $token : '';
}

/** La règle que l'API oppose au mot de passe, avec ses valeurs à elle ; null si ce n'est pas lui. */
function passwordRuleMessage(?string $body): ?string
{
    $detail = json_decode((string) $body, true)['detail'] ?? null;
    foreach (is_array($detail) ? $detail : [] as $error) {
        if (($error['loc'][1] ?? '') !== 'password') {
            continue;
        }
        return match ($error['type'] ?? '') {
            'string_too_short' => t('errors.password_min_length', ['min' => $error['ctx']['min_length']]),
            'string_too_long' => t('activate.password_too_long', ['max' => $error['ctx']['max_length']]),
            'password_too_many_bytes' => t('activate.password_too_long', ['max' => $error['ctx']['max_bytes']]),
            default => null,
        };
    }
    return null;
}

/**
 * Envoie le mot de passe à l'API.
 *
 * @return array{state: string, message: ?string} state : `done`, `invalid` (lien à redemander)
 *                                                ou `form` (à corriger, avec son message)
 */
function confirmActivation(string $token, string $password): array
{
    $result = forwardToBackend(
        path: 'account-activation/confirm',
        method: 'POST',
        body: (string) json_encode(['token' => $token, 'password' => $password])
    );
    $message = match ($result['status']) {
        200, 400 => null,
        422 => passwordRuleMessage($result['body']) ?? t('errors.unexpected'),
        429 => t('activate.too_many_attempts'),
        default => t('errors.unexpected'),
    };
    $state = match ($result['status']) {
        200 => 'done',
        400 => 'invalid',
        default => 'form',
    };
    if ($state === 'form') {
        getLogger()->warning('Account activation not done, API status ' . $result['status']);
    }
    return ['state' => $state, 'message' => $message];
}

/** @return array{state: string, message: ?string} ce que le formulaire envoyé donne */
function submitActivation(string $token, mixed $password, mixed $confirmation): array
{
    if ($token === '') {
        return ['state' => 'missing', 'message' => null];
    }
    if (!is_string($password) || $password !== $confirmation) {
        return ['state' => 'form', 'message' => t('activate.password_mismatch')];
    }
    return confirmActivation($token, $password);
}
