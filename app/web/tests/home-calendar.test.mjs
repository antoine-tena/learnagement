// L'agenda de l'accueil passe par l'API : ni tiers, ni lien dans la page.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { afterEach, test } from 'node:test';

import { eventTemplate, loadEvents } from '../scripts/home/calendar.js';

const readWebFile = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const nativeFetch = globalThis.fetch;

afterEach(() => {
    globalThis.fetch = nativeFetch;
});

test("aucun fichier de l'accueil ni en-tête CSP ne cite un relais tiers", () => {
    for (const path of [
        'views/dashboard/home/view.php',
        'scripts/home/calendar.js',
        'container/apache.conf',
        'container/ssl.conf',
    ]) {
        assert.doesNotMatch(readWebFile(path), /corsproxy/, path);
    }
});

test("la bibliothèque du calendrier ne signale pas la visite à un tiers", () => {
    assert.match(readWebFile('scripts/home/calendar.js'), /usageStatistics: false/);
});

test("la page n'écrit pas le lien de l'agenda", () => {
    assert.doesNotMatch(readWebFile('views/dashboard/home/view.php'), /\['url'\]/);
});

test("les séances viennent du proxy, avec leurs dates", async () => {
    const calledUrls = [];
    globalThis.fetch = async (url) => {
        calledUrls.push(url);
        return Response.json([
            {
                title: 'TD',
                start: '2026-12-21T08:00:00Z',
                end: '2026-12-21T09:30:00Z',
                location: 'A-101',
                description: '',
            },
        ]);
    };
    const { events } = await loadEvents('/user/101/calendars/events');
    assert.deepEqual(calledUrls, ['/api.php?path=%2Fuser%2F101%2Fcalendars%2Fevents']);
    assert.equal(events[0].title, 'TD');
    assert.equal(events[0].start.toISOString(), '2026-12-21T08:00:00.000Z');
});

test('un lien refusé et une panne ont chacun leur message, traduit', async () => {
    const messages = JSON.parse(readWebFile('locales/fr.json')).js.calendar;
    for (const [status, key] of [
        [422, 'link_refused'],
        [502, 'unavailable'],
    ]) {
        globalThis.fetch = async () => new Response('{}', { status });
        assert.deepEqual(await loadEvents('/user/101/calendars/events'), { errorKey: `calendar.${key}` });
        assert.equal(typeof messages[key], 'string');
    }
});

test("le texte d'une séance est échappé", () => {
    const html = eventTemplate({ title: '<img src=x onerror=alert(1)>', location: '<b>', body: '"' });
    assert.doesNotMatch(html, /<img|<b>/);
});
