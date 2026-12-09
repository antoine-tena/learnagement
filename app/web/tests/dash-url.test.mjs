// L'adresse de Dash : un chemin du même hôte quand il est servi sous le web, sinon son port.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function dashUrl(env) {
    const pairs = Object.entries(env).map(([key, value]) => `'${key}' => '${value}'`);
    const code = `require 'utils/dashUrl.php'; echo dashUrl([${pairs}], 'serveur', 'etudiant');`;
    return execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' });
}

test('sous un chemin du web, l’adresse reste sur le même hôte : le cookie suit', () => {
    const env = { ENV: 'prod', FRONT_DASH_URL: 'https://www.learn.example.org/dash' };
    assert.equal(dashUrl(env), '/dash/etudiant/');
});

test('sans chemin, Dash est sur son port, au nom que le navigateur a utilisé', () => {
    const env = { ENV: 'prod', FRONT_DASH_URL: 'https://machine:8050', FRONT_DASH_PORT: '8050' };
    assert.equal(dashUrl(env), 'https://serveur:8050/etudiant/');
});

test('en dev, en http', () => {
    const env = { ENV: 'dev', FRONT_DASH_PORT: '48050' };
    assert.equal(dashUrl(env), 'http://serveur:48050/etudiant/');
});
