<?php
$currentLocale = function_exists('i18n_get_locale') ? i18n_get_locale() : 'fr';
$currentUri = is_string($_SERVER['REQUEST_URI'] ?? null) ? $_SERVER['REQUEST_URI'] : '/';
$safeRedirect = function_exists('i18n_sanitize_redirect') ? i18n_sanitize_redirect($currentUri) : '/';
$labelGroup = function_exists('t') ? t('nav.language') : 'Langue';
$supportedLocales = defined('I18N_SUPPORTED_LOCALES') ? I18N_SUPPORTED_LOCALES : ['fr', 'en'];
?>
<div role="group" aria-label="<?= $t->e($labelGroup) ?>" class="inline-flex items-center rounded-md border border-white/25 text-xs font-semibold overflow-hidden">
    <?php foreach ($supportedLocales as $localeCode): ?>
        <?php
            $isActive = $localeCode === $currentLocale;
            $switchHref = '/lang?lang=' . rawurlencode($localeCode) . '&redirect=' . rawurlencode($safeRedirect);
            $ariaLabel = function_exists('t') ? t('nav.switch_to_' . $localeCode) : strtoupper($localeCode);
            $activeClasses = $isActive ? 'bg-white text-primary' : 'text-on-primary/80 hover:bg-white/15';
        ?>
        <a
            href="<?= $t->e($switchHref) ?>"
            hreflang="<?= $t->e($localeCode) ?>"
            aria-label="<?= $t->e($ariaLabel) ?>"
            aria-current="<?= $isActive ? 'true' : 'false' ?>"
            class="px-2 py-1 transition-colors <?= $t->e($activeClasses) ?>"
        ><?= $t->e(strtoupper($localeCode)) ?></a>
    <?php endforeach; ?>
</div>
