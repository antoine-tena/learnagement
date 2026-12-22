<?php
// Un réglage de l'établissement : une adresse mail devient un lien, un réglage vide se voit.
$value = $value ?? null;
?>
<?php if ($value === null) : ?>
    <em class="text-amber-800"><?= $t->e(t('legal.to_fill')) ?></em>
<?php elseif (filter_var($value, FILTER_VALIDATE_EMAIL) !== false) : ?>
    <a class="underline" href="<?= $t->mailto($value) ?>"><?= $t->e($value) ?></a>
<?php else : ?>
    <?= $t->e($value) ?>
<?php endif; ?>
