<?php

$outcome = submitActivation(activationToken(), $_POST['password'] ?? null, $_POST['confirmation'] ?? null);

// Un jeton servi ou refusé ne resservira pas.
if ($outcome['state'] === 'done' || $outcome['state'] === 'invalid') {
    rememberActivationToken(null);
}
if ($outcome['state'] === 'done') {
    Alert::success(t('activate.success'));
    $t->router->redirect('login');
}

echo $t->render('base/activate_account', $outcome);
