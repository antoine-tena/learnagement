<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('legal.notice.title')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<article class="mx-auto w-full max-w-3xl px-6 py-12 leading-relaxed text-gray-800">
    <h1 class="text-3xl font-semibold text-gray-900"><?= $t->e(t('legal.notice.title')) ?></h1>
    <p class="mt-4"><?= $t->e(t('legal.notice.intro')) ?></p>

    <dl class="mt-8 space-y-4">
        <div>
            <dt class="font-semibold"><?= $t->e(t('legal.notice.publisher')) ?></dt>
            <dd><?= $t->component('legal_setting', ['value' => $publisher]) ?></dd>
        </div>
        <div>
            <dt class="font-semibold"><?= $t->e(t('legal.notice.director')) ?></dt>
            <dd><?= $t->component('legal_setting', ['value' => $director]) ?></dd>
        </div>
        <div>
            <dt class="font-semibold"><?= $t->e(t('legal.notice.host')) ?></dt>
            <dd><?= $t->component('legal_setting', ['value' => $hostingProvider]) ?></dd>
        </div>
        <div>
            <dt class="font-semibold"><?= $t->e(t('legal.notice.contact')) ?></dt>
            <dd><?= $t->component('legal_setting', ['value' => $contact]) ?></dd>
        </div>
    </dl>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.notice.software_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.notice.software')) ?></p>
    <p class="mt-3"><a class="underline" href="https://github.com/FlavienVernier/learnagement"><?= $t->e(t('legal.notice.source_code')) ?></a></p>
    <p class="mt-3"><?= $t->e(t('legal.notice.maps')) ?></p>
</article>
<?php $t->endSlot(); ?>
