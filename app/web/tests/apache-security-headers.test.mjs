// Les en-têtes de sécurité HTTP sont posés par Apache (HSTS en HTTPS seulement, CSP en Report-Only).
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const CONTAINER_DIR = join(WEB_DIR, 'container');

for (const virtualHost of ['apache.conf', 'ssl.conf']) {
    test(`${virtualHost} pose X-Content-Type-Options, Referrer-Policy et CSP Report-Only`, () => {
        const config = readFileSync(join(CONTAINER_DIR, virtualHost), 'utf8');
        assert.match(config, /Header always set X-Content-Type-Options "nosniff"/);
        assert.match(config, /Header always set Referrer-Policy "/);
        assert.match(config, /Header always set Content-Security-Policy-Report-Only "/);
    });
}

for (const virtualHost of ['apache.conf', 'ssl.conf']) {
    test(`${virtualHost} garde le jeton d’activation hors du journal d’accès`, () => {
        const config = readFileSync(join(CONTAINER_DIR, virtualHost), 'utf8');
        const logs = config.split('\n').filter((line) => line.trim().startsWith('CustomLog'));
        assert.equal(logs.length, 2);
        const activationLog = logs.find((line) => line.includes('=~ m#'));
        assert.ok(activationLog.includes('%m /activateAccount'), activationLog);
        assert.doesNotMatch(activationLog, /%r|%q|Referer/);
        assert.ok(logs.some((line) => line.includes('vhost_combined') && line.includes('!~ m#')));
    });
}

test('ssl.conf active HSTS et apache.conf ne l’active pas en HTTP', () => {
    const httpConf = readFileSync(join(CONTAINER_DIR, 'apache.conf'), 'utf8');
    const httpsConf = readFileSync(join(CONTAINER_DIR, 'ssl.conf'), 'utf8');
    assert.match(httpsConf, /Header always set Strict-Transport-Security /);
    assert.doesNotMatch(httpConf, /Strict-Transport-Security/);
});

test('Containerfile active mod_headers', () => {
    const containerfile = readFileSync(join(WEB_DIR, 'Containerfile'), 'utf8');
    assert.match(containerfile, /a2enmod headers/);
});
