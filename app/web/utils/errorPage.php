<?php

// Une erreur va au journal, jamais à l'écran : la personne lit une phrase claire.

require_once __DIR__ . '/../config.php';
require_once __DIR__ . '/i18n.php';

/**
 * Ce qui se journalise d'une erreur : sa nature et son endroit. Jamais son message, qui peut
 * porter une donnée personnelle ou un lien d'agenda.
 */
function errorLogLine(Throwable $exception): string
{
    return get_class($exception) . ' (code ' . $exception->getCode() . ') at '
        . $exception->getFile() . ':' . $exception->getLine();
}

/** La page d'erreur, à la place de tout ce qui était en cours d'écriture. */
function showErrorPage(Template $t): void
{
    while (ob_get_level() > 0) {
        ob_end_clean();
    }
    http_response_code(500);
    try {
        echo $t->render('base/error');
    } catch (Throwable $exception) {
        // La page d'erreur elle-même a échoué : la phrase seule, sans gabarit.
        getLogger()->error('Error page failed: ' . errorLogLine($exception));
        echo $t->e(t('errors.unexpected'));
    }
}

/** À poser avant monitoring_init(), qui l'appelle à la suite de son propre envoi. */
function registerErrorPage(Template $t): void
{
    ini_set('display_errors', '0');
    set_exception_handler(static function (Throwable $exception) use ($t): void {
        getLogger()->error('Uncaught ' . errorLogLine($exception));
        showErrorPage($t);
    });
}
