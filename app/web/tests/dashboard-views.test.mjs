import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const VIEWS_DIR = join(WEB_DIR, 'views');
const DASHBOARD_DIR = join(VIEWS_DIR, 'dashboard');

function listPhpFiles(dir) {
    const files = [];
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
        const fullPath = join(dir, entry.name);
        if (entry.isDirectory()) {
            files.push(...listPhpFiles(fullPath));
        } else if (entry.name.endsWith('.php')) {
            files.push(fullPath);
        }
    }
    return files;
}

test('chaque vue rendue par index.php existe dans views/', () => {
    const indexSource = readFileSync(join(WEB_DIR, 'index.php'), 'utf8');
    const matches = [...indexSource.matchAll(/\$t->render\(\s*['"]([^'"]+)['"]/g)];
    assert.ok(matches.length > 0, 'Aucune vue trouvée dans index.php');

    for (const [, viewName] of matches) {
        const viewPath = join(VIEWS_DIR, `${viewName.replace(/\./g, '/')}.php`);
        assert.equal(existsSync(viewPath), true, `Vue introuvable : ${viewPath}`);
    }
});

test('chaque feuille de style et inclusion locale des vues dashboard existe', () => {
    assert.equal(existsSync(join(DASHBOARD_DIR, '@post')), false);
    assert.equal(existsSync(join(DASHBOARD_DIR, '@stylesheet')), false);

    for (const file of listPhpFiles(DASHBOARD_DIR)) {
        const source = readFileSync(file, 'utf8');
        for (const [, sheet] of source.matchAll(/\$t->stylesheet\(\s*['"]([^'"]+)['"]\s*\)/g)) {
            const cssPath = join(VIEWS_DIR, `${sheet.replace(/\./g, '/')}.css`);
            assert.equal(existsSync(cssPath), true, `CSS introuvable (${file}) : ${cssPath}`);
        }
        for (const [, rel] of source.matchAll(/include\s+__DIR__\s*\.\s*['"]\/([^'"]+)['"]/g)) {
            const incPath = join(dirname(file), rel);
            assert.equal(existsSync(incPath), true, `Inclusion introuvable (${file}) : ${incPath}`);
        }
    }
});
