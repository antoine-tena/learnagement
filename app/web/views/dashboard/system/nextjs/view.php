<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('system.dashboard_nextjs_learnagement')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<?php
    require_once("./config.php");
    loadEnv(".");

    $type = $_SESSION['type'];
?>

<?php
    $protocol = ($_ENV['FRONT_NEXTAUTH_PROTOCOL'] ?? '') === 'https' || ($_ENV['ENV'] ?? '') === 'prod' ? 'https' : 'http';
    $dash_url = $protocol . '://' . $_SERVER['SERVER_NAME'] . ':' . $_ENV['FRONT_NEXTAUTH_PORT'] . '/';

    header("Location: " . $dash_url);
    exit();
?>

<?php $t->endSlot(); ?>
