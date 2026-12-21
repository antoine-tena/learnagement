<!DOCTYPE html>
<html lang="<?= $t->e(function_exists('i18n_get_locale') ? i18n_get_locale() : 'fr') ?>">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?= $t->e($t->slot('title', 'Learnagement')) ?></title>
    <link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32x32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/assets/favicon-16x16.png">
    <link rel="icon" href="/assets/favicon.ico">
    <!-- Using CND -->
    <!-- Tailwindcsss -->
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    <!-- Flowbite -->
    <link href="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.css" rel="stylesheet" />
    <!-- Extension -->
    <link rel="stylesheet" href="/theme/theme.css">
    <link rel="stylesheet" href="/theme/tailwind.extension.css">
    <?= $t->slot('stylesheet') ?>
    <?php if (function_exists('i18n_client_catalog')) : ?>
        <script>window.__LEARNAGEMENT_I18N__ = <?= json_encode(i18n_client_catalog(), JSON_HEX_TAG | JSON_HEX_AMP) ?>;</script>
        <script src="/scripts/i18n.js"></script>
    <?php endif; ?>
</head>
<body>
    <?= $t->slot('body') ?>
    <?php $toasts = Alert::flush(); ?>
    <div class="absolute bottom-4 right-4 flex flex-col gap-4 z-50">
        <?php foreach($toasts as $toast) : ?>
            <?= $t->component('toast', props:['type' => $toast['type'], 'message' => $toast['message']]) ?>
        <?php endforeach; ?>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.js"></script>
<?php
    $monitoringDsn = trim((string) (getenv('MONITORING_DSN') ?: ''));
    if ($monitoringDsn !== '') :
        $monitoringConfig = [
            'dsn' => $monitoringDsn,
            'environment' => (string) (getenv('ENV') ?: 'dev'),
            'userId' => $_SESSION['user']['id'] ?? null,
        ];
?>
    <script>window.__LEARNAGEMENT_MONITORING__ = <?= json_encode($monitoringConfig, JSON_UNESCAPED_SLASHES) ?>;</script>
    <script type="module" src="/scripts/monitoring.js"></script>
<?php endif; ?>
</body>
</html>
