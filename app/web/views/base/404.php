<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('errors.not_found_title')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
    <?php http_response_code(404); ?>
    <div class="grid grow min-h-full place-items-center px-6 py-24 sm:py-32 lg:px-8">
        <div class="text-center">
            <p class="text-base font-semibold text-accent">404</p>
            <h1 class="mt-4 text-5xl font-semibold tracking-tight text-balance sm:text-7xl"><?= $t->e(t('errors.not_found_heading')) ?></h1>
            <p class="mt-6 text-lg font-medium text-pretty sm:text-xl/8"><?= $t->e(t('errors.not_found_message')) ?></p>
        </div>
    </div>
<?php $t->endSlot(); ?>
