// Menu des projets par rôle et blocage des écritures envoyées depuis un projet.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const RUN_PHP = join(dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'run.sh');

function runPhpSnippet(code, env = {}) {
    return execFileSync(RUN_PHP, ['php', '-r', code], {
        encoding: 'utf8',
        env: { ...process.env, ...env },
    }).trim();
}

const MANIFEST = JSON.stringify([
    { name: 'mes-absences', title: 'Mes absences', roles: ['etudiant'] },
    { name: 'notes-jury', title: 'Notes jury', roles: ['enseignant'] },
]);

test('un enseignant ne voit pas un projet réservé aux étudiants dans son menu', () => {
    const code = `
        putenv('PROJECTS_MANIFEST=' . ${JSON.stringify(MANIFEST)});
        require 'utils/projects.php';
        $visible = getVisibleProjects(['type' => 'enseignant']);
        echo json_encode(array_column($visible, 'name'));
    `;
    const result = JSON.parse(runPhpSnippet(code));
    assert.deepEqual(result, ['notes-jury']);
});

test('un étudiant voit le projet qui lui est ouvert', () => {
    const code = `
        putenv('PROJECTS_MANIFEST=' . ${JSON.stringify(MANIFEST)});
        require 'utils/projects.php';
        $visible = getVisibleProjects(['type' => 'etudiant']);
        echo json_encode(array_column($visible, 'name'));
    `;
    const result = JSON.parse(runPhpSnippet(code));
    assert.deepEqual(result, ['mes-absences']);
});

test('une écriture avec Origin d’un projet est refusée', () => {
    const code = `
        putenv('PROJECTS_MANIFEST=' . ${JSON.stringify(MANIFEST)});
        require 'utils/projects.php';
        $blocked = isCrossOriginProjectWrite('https://mes-absences.localhost', 'www.localhost');
        $sameHost = isCrossOriginProjectWrite('https://www.localhost', 'www.localhost');
        echo json_encode(['blocked' => $blocked, 'sameHost' => $sameHost]);
    `;
    const result = JSON.parse(runPhpSnippet(code));
    assert.equal(result.blocked, true);
    assert.equal(result.sameHost, false);
});

test('l’adresse d’un projet porte le port HTTPS de Traefik quand ce n’est pas 443', () => {
    const code = `
        putenv('TRAEFIK_MODE=local');
        putenv('DOMAIN=localhost');
        require 'utils/projects.php';
        putenv('TRAEFIK_HTTPS_PORT=18443');
        $custom = buildProjectUrl('mes-absences', 'abc');
        putenv('TRAEFIK_HTTPS_PORT=443');
        echo json_encode([$custom, buildProjectUrl('mes-absences', 'abc')]);
    `;
    assert.deepEqual(JSON.parse(runPhpSnippet(code)), [
        'https://mes-absences.localhost:18443/?pass=abc',
        'https://mes-absences.localhost/?pass=abc',
    ]);
});
