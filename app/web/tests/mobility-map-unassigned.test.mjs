// L'étudiant sans place lit ce qui s'est passé, qui contacter et ce qui reste possible.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const TESTS_DIR = dirname(fileURLToPath(import.meta.url));
const HARNESS = join(TESTS_DIR, 'mobility-map', 'harness.mjs');
const MAP_PAGE = 'views/dashboard/mobility/map/view.php';
const NOTICE_TEXTS = [
    'unassigned_title',
    'unassigned_what_happened',
    'unassigned_who_to_contact',
    'unassigned_what_remains',
];

function runPage(scenario) {
    return JSON.parse(execFileSync(process.execPath, [HARNESS, MAP_PAGE, scenario], { encoding: 'utf8' }));
}

const readText = (path) => readFileSync(join(TESTS_DIR, '..', path), 'utf8');

test('un étudiant sans place voit le message, sans les quotas de sa filière', () => {
    const page = runPage('sans-place');

    assert.equal(page.hiddenElements.includes('unassignedNotice'), false);
    assert.equal(page.hiddenElements.includes('studentQuotaContainer'), true);
    assert.equal(page.apiCalls.some((call) => call.includes('/quota')), false);
});

for (const scenario of ['affecte', 'sans-voeu', 'student']) {
    test(`le scénario « ${scenario} » ne voit pas le message`, () => {
        assert.equal(runPage(scenario).hiddenElements.includes('unassignedNotice'), true);
    });
}

test('le message est écrit en français et en anglais, sans adresse inventée', () => {
    const view = readText(MAP_PAGE);
    for (const lang of ['fr', 'en']) {
        const texts = JSON.parse(readText(`locales/${lang}.json`)).mobility_map;
        for (const key of NOTICE_TEXTS) {
            assert.ok(view.includes(`t('mobility_map.${key}')`), key);
            assert.ok(texts[key], `${lang} ${key}`);
            assert.doesNotMatch(texts[key], /@|https?:/);
        }
    }
});
