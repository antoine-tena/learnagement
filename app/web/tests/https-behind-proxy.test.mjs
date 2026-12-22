// Derrière Traefik, qui termine le TLS, les liens du web restent en https.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function runPhpSnippet(code) {
    return execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' }).trim();
}

test('X-Forwarded-Proto donne le https, seulement depuis le proxy de confiance', () => {
    const code = `
        require 'utils/router.php';
        putenv('TRUSTED_PROXY_IPS=172.28.0.2');
        $router = new Router('');
        $router->post('/login', 'login-post', fn() => null);
        $_SERVER['HTTP_HOST'] = 'www.localhost:18443';
        $_SERVER['HTTP_X_FORWARDED_PROTO'] = 'https';
        $_SERVER['REMOTE_ADDR'] = '172.28.0.2';
        $fromTraefik = $router->href('login-post');
        $_SERVER['REMOTE_ADDR'] = '172.28.0.9';
        echo json_encode([$fromTraefik, $router->href('login-post')]);
    `;
    assert.deepEqual(JSON.parse(runPhpSnippet(code)), [
        'https://www.localhost:18443/login',
        'http://www.localhost:18443/login',
    ]);
});
