// Une personne bloquée par la limite de débit ne doit pas croire son mot de passe faux.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function failureMessage(status) {
    const code = `require 'utils/loginFailure.php'; echo loginFailureMessage(${status});`;
    return execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' });
}

test('un 429 dit qu’il y a eu trop d’essais', () => {
    assert.equal(failureMessage(429), "Trop d'essais de connexion : réessayez dans une minute.");
});

test('un refus garde le message habituel', () => {
    assert.equal(failureMessage(401), 'Incorrect login or password.');
});
