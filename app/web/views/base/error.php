<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('errors.unexpected')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
    <div class="grid grow min-h-full place-items-center px-6 py-24 sm:py-32 lg:px-8">
        <div class="text-center" role="alert">
            <h1 class="text-3xl font-semibold tracking-tight text-balance"><?= $t->e(t('errors.unexpected')) ?></h1>
            <p class="mt-6 text-lg font-medium text-pretty"><?= $t->e(t('errors.unexpected_detail')) ?></p>
            <a href="/" class="mt-8 inline-block text-blue-600 hover:underline"><?= $t->e(t('errors.back_home')) ?></a>
        </div>
    </div>
<?php $t->endSlot(); ?>
