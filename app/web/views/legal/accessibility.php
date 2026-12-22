<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('legal.accessibility.title')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<article class="mx-auto w-full max-w-3xl px-6 py-12 leading-relaxed text-gray-800">
    <h1 class="text-3xl font-semibold text-gray-900"><?= $t->e(t('legal.accessibility.title')) ?></h1>
    <p class="mt-4"><?= $t->e(t('legal.accessibility.intro')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.accessibility.status_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.accessibility.status')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.accessibility.known_title')) ?></h2>
    <ul class="mt-3 list-disc space-y-1 pl-6">
        <li><?= $t->e(t('legal.accessibility.known_charts')) ?></li>
        <li><?= $t->e(t('legal.accessibility.known_keyboard')) ?></li>
        <li><?= $t->e(t('legal.accessibility.known_text')) ?></li>
    </ul>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.accessibility.contact_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.accessibility.contact')) ?></p>
    <dl class="mt-3">
        <dt class="font-semibold"><?= $t->e(t('legal.accessibility.contact_label')) ?></dt>
        <dd><?= $t->component('legal_setting', ['value' => $contact]) ?></dd>
    </dl>
    <p class="mt-3"><?= $t->e(t('legal.accessibility.defender')) ?></p>
    <p class="mt-3"><a class="underline" href="https://www.defenseurdesdroits.fr/"><?= $t->e(t('legal.accessibility.defender_link')) ?></a></p>
</article>
<?php $t->endSlot(); ?>
