// Suivi du lancement de l'affectation : un 409 se suit comme un lancement, une erreur se traduit.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

globalThis.window = globalThis;
globalThis.__LEARNAGEMENT_I18N__ = JSON.parse(readFileSync(new URL('../locales/en.json', import.meta.url), 'utf8')).js;
await import('../scripts/i18n.js');
const { runAssignmentExec } = await import('../scripts/mobility-admin/assignment.js');
const { fetchMobilityQuotas, saveMobilityQuotas } = await import('../scripts/mobility-admin/quotas.js');

function fakePage(statusResponse) {
    const alerts = [];
    const polls = [];
    const elements = new Map();
    globalThis.alert = (message) => alerts.push(message);
    globalThis.setInterval = (callback) => polls.push(callback);
    globalThis.clearInterval = () => undefined;
    globalThis.document = {
        querySelectorAll: () => [],
        getElementById: (id) => {
            if (!elements.has(id)) {
                elements.set(id, { style: {}, innerText: '', classList: { add: () => undefined, remove: () => undefined } });
            }
            return elements.get(id);
        },
    };
    globalThis.fetch = async (url) => (url.endsWith('/run')
        ? { ok: false, status: 409 }
        : { ok: true, status: 200, json: async () => statusResponse });
    return { alerts, polls, elements };
}

test('un second lancement reçoit 409 : la page le dit et suit le calcul en cours', async () => {
    const page = fakePage({ is_running: true, progress: 50, step: 'Étape 3', error: null });

    await runAssignmentExec();
    await page.polls[0]();

    assert.deepEqual(page.alerts, ['An assignment is already running.']);
    assert.equal(page.elements.get('assignmentProgressPercent').innerText, '50%');
});

test('un calcul interrompu est annoncé dans la langue de la page', async () => {
    const page = fakePage({
        is_running: false, progress: 30, step: 'Étape 2', error: 'Le calcul a été interrompu', error_code: 'interrupted',
    });

    await runAssignmentExec();
    await page.polls[0]();

    assert.equal(
        page.alerts.at(-1),
        'Algorithm error: the computation was interrupted, no assignment was changed. Run it again.',
    );
});

test('l’année scolaire des quotas vient de l’API : affichée, puis envoyée au lancement', async () => {
    const { elements } = fakePage({});
    const requests = [];
    globalThis.fetch = async (url, options = {}) => {
        requests.push({ url, body: options.body ? JSON.parse(options.body) : null });
        const answer = url.endsWith('school-year') ? { annee_scolaire: '2026-2027' } : [];
        return { ok: true, status: 200, json: async () => answer };
    };

    await fetchMobilityQuotas();
    await saveMobilityQuotas().catch(() => undefined);
    await runAssignmentExec();

    const bodyOf = (path) => requests.find((request) => request.url.endsWith(path) && request.body).body;
    assert.equal(elements.get('quotasSchoolYear').innerText, '2026-2027');
    assert.equal(requests[1].url.includes('annee_scolaire=2026-2027'), true);
    assert.equal(bodyOf('mobility-quotas').annee_scolaire, '2026-2027');
    assert.equal(bodyOf('assignment/run').annee_scolaire, '2026-2027');
});
