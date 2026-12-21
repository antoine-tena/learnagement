<?php

// Les règles PHPStan de l'application, incluses par phpstan.neon.dist. Un fichier PHP plutôt que
// neon : les classes doivent être chargées avant que PHPStan ne construise son conteneur.

require_once __DIR__ . '/SafeExpression.php';
require_once __DIR__ . '/HtmlContext.php';
require_once __DIR__ . '/EscapedOutputRule.php';
require_once __DIR__ . '/DebugOutputRule.php';

return [
    'rules' => [
        Learnagement\Web\PHPStan\EscapedOutputRule::class,
        Learnagement\Web\PHPStan\DebugOutputRule::class,
    ],
];
