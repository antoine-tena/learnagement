<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

registerTest('stage form: a start date already taken is said in French and English', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        $messages = [
            'fr' => 'Cet étudiant a déjà un stage qui commence à cette date.',
            'en' => 'This student already has an internship starting on this date.',
        ];
        foreach ($messages as $locale => $message) {
            $localized = "{$cookie}; lnm_lang={$locale}";
            $res = postStage($base, $localized, ['date_debut' => '2026-04-01']);
            assertSame("{$base}/dashboard/create-stage", $res['headers']['location'] ?? '');
            $page = html_entity_decode(createStagePage($base, $localized), ENT_QUOTES);
            assertStringContains($message, $page);
            assertStringContains('value="' . REFILLED_COMPANY . '"', $page);
        }
    });
});

registerTest('stage form: a job title may hold 255 characters', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        $page = createStagePage($base, $cookie);
        assertTrue(preg_match('/name="intitule"[^>]*maxlength="255"/', $page) === 1, 'bridé');
    });
});
