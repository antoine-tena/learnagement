import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

const SCRIPTS_DIR = new URL('../scripts/mobility-admin/', import.meta.url);
const FETCH_URL = /fetch\(\s*([`'"])([^`'"]*)\1/g;

// Le navigateur n'atteint l'API que par le proxy PHP : une URL qui ne passe pas par
// /api.php?path= tombe sur le routeur du web et rend une 404.
test("chaque appel de l'administration de la mobilité passe par le proxy", () => {
    for (const file of readdirSync(SCRIPTS_DIR)) {
        const source = readFileSync(new URL(file, SCRIPTS_DIR), 'utf8');
        for (const [, , url] of source.matchAll(FETCH_URL)) {
            assert.match(url, /^\/api\.php\?/, `${file} : ${url}`);
        }
    }
});
