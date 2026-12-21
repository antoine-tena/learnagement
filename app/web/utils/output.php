<?php

// Tout ce qu'une page affiche est échappé : $t->e() en HTML, $t->js() en JavaScript. Ces trois
// noms disent qu'un affichage ne l'est pas, et pourquoi. La règle PHPStan de tools/phpstan/
// refuse le reste.

/** Du HTML construit par l'application elle-même, ses valeurs déjà échappées. */
function raw_html(string $html): string
{
    return $html;
}

/** Le corps d'une réponse `application/json`. */
function json_body(mixed $payload): string
{
    return (string) json_encode($payload);
}

/** Le corps d'une réponse de l'API, relayé sous son Content-Type JSON. */
function relayed_body(?string $body): string
{
    return $body ?? '';
}
