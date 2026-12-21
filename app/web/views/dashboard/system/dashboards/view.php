<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('system.dash_plotly_dashboard_learnagement')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<?php
    require_once("./config.php");
    require_once("./utils/dashUrl.php");
    loadEnv(".");

    $type = $_SESSION['type'];
?>

<?php
    $dash_url = dashUrl($_ENV, $_SERVER['SERVER_NAME'], $type);

    setTokenCookie($_SESSION["jwt_token"], 0);
    header("Location: " . $dash_url);
    exit();
?>

<?php $t->endSlot(); ?>
