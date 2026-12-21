<?php

require_once __DIR__ . '/i18n.php';

const HTTP_TOO_MANY_REQUESTS = 429;

/** Le message montré quand `/token` ne rend pas de jeton, selon le statut de l'API. */
function loginFailureMessage(int $status): string
{
    if ($status === HTTP_TOO_MANY_REQUESTS) {
        return t('auth.too_many_attempts');
    }

    return t('auth.login_failed');
}
