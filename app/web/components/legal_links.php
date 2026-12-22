<?php $class = $class ?? ''; ?>
<nav aria-label="<?= $t->e(t('legal.links.label')) ?>" class="<?= $t->e($class) ?>">
    <ul class="flex flex-wrap justify-center gap-x-4 gap-y-1 text-sm">
        <li><a class="underline" href="<?= $t->e($t->router->href('legal-notice')) ?>"><?= $t->e(t('legal.links.notice')) ?></a></li>
        <li><a class="underline" href="<?= $t->e($t->router->href('legal-privacy')) ?>"><?= $t->e(t('legal.links.privacy')) ?></a></li>
        <li><a class="underline" href="<?= $t->e($t->router->href('legal-accessibility')) ?>"><?= $t->e(t('legal.links.accessibility')) ?></a></li>
    </ul>
</nav>
