<?php $t->extend('layouts/base'); ?>

<?php $t->startSlot('title'); ?><?= $t->e(t('legal.privacy.title')) ?><?php $t->endSlot(); ?>

<?php $t->startSlot('content'); ?>
<article class="mx-auto w-full max-w-3xl px-6 py-12 leading-relaxed text-gray-800">
    <h1 class="text-3xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.title')) ?></h1>
    <p class="mt-4"><?= $t->e(t('legal.privacy.intro')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.summary_title')) ?></h2>
    <ul class="mt-3 list-disc space-y-1 pl-6">
        <li><?= $t->e(t('legal.privacy.summary_no_ads')) ?></li>
        <li><?= $t->e(t('legal.privacy.summary_directory')) ?></li>
        <li><?= $t->e(t('legal.privacy.summary_rights')) ?></li>
    </ul>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.controller_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.controller')) ?></p>
    <dl class="mt-3">
        <dt class="font-semibold"><?= $t->e(t('legal.privacy.dpo')) ?></dt>
        <dd><?= $t->component('legal_setting', ['value' => $dpoContact]) ?></dd>
    </dl>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.data_title')) ?></h2>
    <div class="mt-4 overflow-x-auto" role="region" tabindex="0" aria-label="<?= $t->e(t('legal.privacy.data_scroll')) ?>">
        <table class="w-full text-left text-sm">
            <thead class="border-b border-gray-300">
                <tr>
                    <th scope="col" class="py-2 pr-4 font-semibold"><?= $t->e(t('legal.privacy.col_data')) ?></th>
                    <th scope="col" class="py-2 pr-4 font-semibold"><?= $t->e(t('legal.privacy.col_viewers')) ?></th>
                </tr>
            </thead>
            <tbody class="divide-y divide-gray-200">
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.identity')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.identity_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.account')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.account_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.grades')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.grades_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.absences')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.absences_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.deliverables')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.deliverables_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.internships')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.internships_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.mobility')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.mobility_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.calendar')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.calendar_viewers')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><?= $t->e(t('legal.privacy.teaching')) ?></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.teaching_viewers')) ?></td>
                </tr>
            </tbody>
        </table>
    </div>
    <p class="mt-3"><?= $t->e(t('legal.privacy.data_admins')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.purpose_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.purpose')) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.legal_basis')) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.algorithm')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.retention_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.retention_active', ['days' => $retentionDays])) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.retention_anonymized')) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.retention_condition')) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.retention_staff')) ?></p>
    <p class="mt-3"><?= $t->e(t('legal.privacy.retention_backups')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.cookies_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.cookies_intro')) ?></p>
    <div class="mt-4 overflow-x-auto" role="region" tabindex="0" aria-label="<?= $t->e(t('legal.privacy.cookies_scroll')) ?>">
        <table class="w-full text-left text-sm">
            <thead class="border-b border-gray-300">
                <tr>
                    <th scope="col" class="py-2 pr-4 font-semibold"><?= $t->e(t('legal.privacy.col_cookie')) ?></th>
                    <th scope="col" class="py-2 pr-4 font-semibold"><?= $t->e(t('legal.privacy.col_purpose')) ?></th>
                    <th scope="col" class="py-2 pr-4 font-semibold"><?= $t->e(t('legal.privacy.col_duration')) ?></th>
                </tr>
            </thead>
            <tbody class="divide-y divide-gray-200">
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>PHPSESSID</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_session')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.until_browser_closes')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>lnm_token</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_token')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.until_logout')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>session</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_dash')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.until_browser_closes')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>lnm_lang</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_lang')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.one_year')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>lnm_activation</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_activation')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.one_hour')) ?></td>
                </tr>
                <tr>
                    <th scope="row" class="py-2 pr-4 align-top font-normal"><code>lnm_project_session</code></th>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.cookie_project')) ?></td>
                    <td class="py-2 pr-4 align-top"><?= $t->e(t('legal.privacy.until_browser_closes')) ?></td>
                </tr>
            </tbody>
        </table>
    </div>
    <p class="mt-3"><?= $t->e(t('legal.privacy.cookies_sso')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.third_parties_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.third_parties_intro')) ?></p>
    <ul class="mt-3 list-disc space-y-1 pl-6">
        <li><?= $t->e(t('legal.privacy.third_osm')) ?></li>
        <?php if ($hasGoogleMaps) : ?>
            <li><?= $t->e(t('legal.privacy.third_google')) ?></li>
        <?php endif; ?>
        <li><?= $t->e(t('legal.privacy.third_dash')) ?></li>
    </ul>
    <p class="mt-3"><?= $t->e(t('legal.privacy.third_calendar')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.logs_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.logs')) ?></p>

    <h2 class="mt-10 text-xl font-semibold text-gray-900"><?= $t->e(t('legal.privacy.rights_title')) ?></h2>
    <p class="mt-3"><?= $t->e(t('legal.privacy.rights_intro')) ?></p>
    <ul class="mt-3 list-disc space-y-1 pl-6">
        <li><?= $t->e(t('legal.privacy.right_access')) ?></li>
        <li><?= $t->e(t('legal.privacy.right_rectification')) ?></li>
        <li><?= $t->e(t('legal.privacy.right_erasure')) ?></li>
        <li><?= $t->e(t('legal.privacy.right_restriction')) ?></li>
        <li><?= $t->e(t('legal.privacy.right_objection')) ?></li>
    </ul>
    <dl class="mt-3">
        <dt class="font-semibold"><?= $t->e(t('legal.privacy.rights_contact')) ?></dt>
        <dd><?= $t->component('legal_setting', ['value' => $dpoContact]) ?></dd>
    </dl>
    <p class="mt-3"><?= $t->e(t('legal.privacy.rights_cnil')) ?></p>
    <p class="mt-3"><a class="underline" href="https://www.cnil.fr/fr/plaintes"><?= $t->e(t('legal.privacy.cnil_link')) ?></a></p>
</article>
<?php $t->endSlot(); ?>
