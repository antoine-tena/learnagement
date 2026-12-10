// Le mode mock CAS (ST-MOCK-...) doit être refusé en production, même si CAS_MOCK_ENABLED=true.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function validateTicket({ env, mockEnabled, ticket }) {
    const code = [
        `putenv('ENV=${env}');`,
        `putenv('CAS_MOCK_ENABLED=${mockEnabled}');`,
        `require 'utils/cas.php';`,
        `echo json_encode(validateCasTicket('${ticket}', 'https://example.invalid/'));`,
    ].join(' ');
    return JSON.parse(execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' }));
}

test('en dev avec CAS_MOCK_ENABLED=true, un ticket ST-MOCK est accepté', () => {
    const result = validateTicket({ env: 'dev', mockEnabled: 'true', ticket: 'ST-MOCK-ETUDIANT' });
    assert.equal(result?.login, 'titgoute');
});

test('en prod avec CAS_MOCK_ENABLED=true, un ticket ST-MOCK est refusé', () => {
    const result = validateTicket({ env: 'prod', mockEnabled: 'true', ticket: 'ST-MOCK-ETUDIANT' });
    assert.equal(result, null);
});
