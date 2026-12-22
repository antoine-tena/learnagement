// Derrière Traefik, GlitchTip est servi sous /suivi : son DSN porte ce préfixe avant le projet.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { parseDsn } from '../scripts/monitoring.js';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');
const PREFIXED_DSN = 'https://abc123@www.example.org/suivi/42';
const EXPECTED_ENDPOINT = 'https://www.example.org/suivi/api/42/store/';

test('navigateur : le préfixe du DSN précède /api', () => {
    assert.equal(parseDsn(PREFIXED_DSN).endpoint, EXPECTED_ENDPOINT);
});

test('PHP : le préfixe du DSN précède /api, et un DSN sans préfixe ne change pas', () => {
    const code = [
        "require 'utils/monitoring.php';",
        `echo monitoring_parse_dsn('${PREFIXED_DSN}')['endpoint'], ' ';`,
        "echo monitoring_parse_dsn('http://abc123@glitchtip:8000/42')['endpoint'];",
    ].join(' ');
    const output = execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' });
    assert.equal(output, `${EXPECTED_ENDPOINT} http://glitchtip:8000/api/42/store/`);
});
