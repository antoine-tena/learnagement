<?php

require_once __DIR__ . '/activation.php';

/** Rien de ces pages ne part dans un Referer ni ne reste en cache. */
function sendActivationHeaders(): void
{
    header('Referrer-Policy: no-referrer');
    header('Cache-Control: no-store');
}

/** Les routes publiques d'activation : la personne n'a pas encore de mot de passe. */
function registerActivationRoutes(Template $t): void
{
    $t->router->get(ACTIVATION_PATH, 'activate-account', static function () use ($t): void {
        sendActivationHeaders();
        if (isset($_GET['token'])) {
            rememberActivationToken($_GET['token']);
            $t->router->redirect('activate-account');
        }
        $state = activationToken() === '' ? 'missing' : 'form';
        echo $t->render('base/activate_account', ['state' => $state, 'message' => null]);
    });

    $t->router->post(ACTIVATION_PATH, 'activate-account-post', static function () use ($t): void {
        sendActivationHeaders();
        echo $t->render('base/@post/activate_account');
    });
}
