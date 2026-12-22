// Saisie des vœux close : un 409 s'explique, les vœux restent lisibles sans rien modifier.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { fetchCampaignStatus } from '../scripts/mobility-map/api.js';

const readTexts = (lang) =>
    JSON.parse(readFileSync(new URL(`../locales/${lang}.json`, import.meta.url), 'utf8')).js;

globalThis.window = globalThis;
globalThis.__LEARNAGEMENT_I18N__ = readTexts('fr');
await import('../scripts/i18n.js');
const { addUniversityToWishes, deleteWish, moveWish, submitWishes } = await import(
    '../scripts/mobility-map/wishes.js'
);

const WISH = { id_partner_university: 2, id_semestre: 9, priority: 1, name: 'Université B', code: 'UB', country: 'Pays B' };

function openPage(wishes = [WISH]) {
    const alerts = [];
    const elements = new Map();
    globalThis.document = {
        getElementById: (id) => {
            if (!elements.has(id)) {
                elements.set(id, { innerText: '', innerHTML: '', classList: { add: () => undefined, remove: () => undefined } });
            }
            return elements.get(id);
        },
    };
    globalThis.ENV = { USER_ID: '42' };
    globalThis.MobilityMapState = {
        campaignOpen: true,
        universitiesById: new Map([['1', { id_partner_university: 1 }]]),
    };
    globalThis.updateMap = () => undefined;
    globalThis.alert = (message) => alerts.push(message);
    globalThis.confirm = () => true;
    globalThis.fetch = async (url) => (url.endsWith('/wishes')
        ? { ok: true, status: 200, json: async () => wishes }
        : { ok: false, status: 409 });
    return { alerts, list: () => elements.get('wishesList').innerHTML };
}

const LATE_WRITES = {
    ajouter: () => addUniversityToWishes(1, 8),
    supprimer: () => deleteWish(2, 9),
    deplacer: () => moveWish(2, 9, 'up'),
    soumettre: () => submitWishes(),
};

for (const [name, write] of Object.entries(LATE_WRITES)) {
    test(`${name} après la clôture : la page l’explique et retire les boutons`, async () => {
        const page = openPage();

        await write();

        assert.deepEqual(page.alerts, [
            'La saisie des vœux est close : votre modification n\'a pas été enregistrée.',
        ]);
        assert.match(page.list(), /Saisie des vœux close/);
        assert.match(page.list(), /Université B/);
        assert.doesNotMatch(page.list(), /submitWishes/);
        assert.match(page.list(), /flex items-center gap-1 hidden/);
    });
}

test('sans aucun vœu, la saisie close s’explique aussi', async () => {
    const page = openPage([]);

    await addUniversityToWishes(1, 8);

    assert.match(page.list(), /Saisie des vœux close/);
});

test('les textes de la saisie close existent en anglais', () => {
    const english = readTexts('en').mobility_map;

    assert.equal(english.wishes_entry_closed, 'Wish entry is closed');
    assert.equal(english.wishes_closed_while_you_were_editing, 'Wish entry is closed: your change was not saved.');
});

test('le statut de campagne distingue la saisie close', async () => {
    globalThis.fetch = async () => ({ ok: true, json: async () => ({ is_open: false, is_closed: true }) });

    const expected = { isOpen: false, isClosed: true, isUnassigned: false };
    assert.deepEqual(await fetchCampaignStatus(), expected);
});
