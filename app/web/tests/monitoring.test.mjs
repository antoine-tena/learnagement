import assert from 'node:assert/strict';
import test from 'node:test';

import { initMonitoring, parseDsn, scrubEvent } from '../scripts/monitoring.js';

test('DSN vide ou invalide : aucun suivi activé', () => {
    assert.equal(parseDsn(''), null);
    assert.equal(parseDsn('   '), null);
    assert.equal(initMonitoring({ dsn: '' }, {}), false);
});

test('DSN valide : parseDsn construit le endpoint GlitchTip', () => {
    const parsed = parseDsn('https://abc123@glitchtip.example.org/42');
    assert.deepEqual(parsed, {
        endpoint: 'https://glitchtip.example.org/api/42/store/',
        publicKey: 'abc123',
    });
});

test('scrubEvent retire mails, logins, jetons, cookies et corps, et garde user.id', () => {
    const cleaned = scrubEvent({
        message: 'Erreur pour alice@example.org avec Bearer secret-token',
        user: { id: 9, email: 'alice@example.org', username: 'alice' },
        extra: { login: 'alice', token: 'jwt-123' },
        request: {
            url: '/dashboard?token=abc',
            data: { secret: '1' },
            cookies: { PHPSESSID: 'xyz' },
            headers: { cookie: 'a=1', authorization: 'Bearer xyz', 'x-ok': '1' },
        },
    });
    const serialized = JSON.stringify(cleaned);
    assert.equal(serialized.includes('alice@example.org'), false);
    assert.equal(serialized.includes('secret-token'), false);
    assert.deepEqual(cleaned.user, { id: 9 });
    assert.deepEqual(cleaned.extra, { login: '[filtered]', token: '[filtered]' });
    assert.equal('data' in cleaned.request, false);
    assert.equal('cookies' in cleaned.request, false);
    assert.equal(cleaned.request.url, '/dashboard');
});

test('initMonitoring envoie un événement filtré sans mail', () => {
    const sent = [];
    const listeners = {};
    const fakeWin = {
        location: { pathname: '/dashboard' },
        addEventListener: (name, fn) => {
            listeners[name] = fn;
        },
        fetch: async (_url, opts) => {
            sent.push(JSON.parse(opts.body));
            return { ok: true };
        },
    };
    const active = initMonitoring(
        { dsn: 'https://pub@glitchtip.example.org/1', environment: 'prod', userId: 5 },
        fakeWin,
    );
    assert.equal(active, true);
    listeners.error({ message: 'Planté pour alice@example.org', error: { name: 'TypeError' } });
    assert.equal(sent.length, 1);
    assert.equal(JSON.stringify(sent[0]).includes('alice@example.org'), false);
    assert.deepEqual(sent[0].user, { id: 5 });
});
