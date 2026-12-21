<?php $t->extend('layouts/dashboard'); ?>

<?php $t->startSlot('title'); ?>Gestion des stages<?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>

<?php require __DIR__ . '/stage/load-students.php'; ?>
<section class="flex flex-col grow relative m-8">
    <div>
<?php require __DIR__ . '/stage/overview.php'; ?>
<?php require __DIR__ . '/stage/filter-bar.php'; ?>
<?php require __DIR__ . '/stage/student-table.php'; ?>
    </div>

<?php require __DIR__ . '/stage/modals.php'; ?>
</section>
<?php $t->endSlot(); ?>