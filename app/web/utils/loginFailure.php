<?php

const HTTP_TOO_MANY_REQUESTS = 429;

/** Le message montré quand `/token` ne rend pas de jeton, selon le statut de l'API. */
function loginFailureMessage(int $status): string
{
    if ($status === HTTP_TOO_MANY_REQUESTS) {
        return "Trop d'essais de connexion : réessayez dans une minute.";
    }

    return 'Incorrect login or password.';
}
