// L'adresse envoyée à l'API n'est celle de X-Forwarded-For que si Traefik, de confiance, l'a posée.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function clientIp({ remote, forwarded, trusted }) {
    const code = [
        `putenv('TRUSTED_PROXY_IPS=${trusted}');`,
        `$_SERVER['REMOTE_ADDR'] = '${remote}';`,
        `$_SERVER['HTTP_X_FORWARDED_FOR'] = '${forwarded}';`,
        `require 'utils/apiProxy.php'; echo getClientIp();`,
    ].join(' ');
    return execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' });
}

test('derrière Traefik de confiance, le dernier maillon de X-Forwarded-For est le client', () => {
    const ip = clientIp({ remote: '172.20.0.5', forwarded: '6.6.6.6, 203.0.113.9', trusted: '172.20.0.0/16' });
    assert.equal(ip, '203.0.113.9');
});

test("hors proxy de confiance, X-Forwarded-For forgé est ignoré", () => {
    const ip = clientIp({ remote: '198.51.100.7', forwarded: '203.0.113.9', trusted: '172.20.0.0/16' });
    assert.equal(ip, '198.51.100.7');
});

test('sans proxy de confiance déclaré, seule la connexion compte', () => {
    const ip = clientIp({ remote: '172.20.0.5', forwarded: '203.0.113.9', trusted: '' });
    assert.equal(ip, '172.20.0.5');
});
