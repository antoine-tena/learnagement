// Les bibliothèques des pages : copiées depuis les paquets figés par pnpm, sans adresse extérieure.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { collectLibraries } from '../container/web-libraries.mjs';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const PAGE_DIRS = ['views', 'components', 'theme', 'scripts'];
const LIBRARY_REFERENCE_PATTERN = /\/lib\/([^"'()\s?#<>]+)/g;
// Images de démonstration de Flowbite, que seule une classe inutilisée par nos pages demanderait.
const UNUSED_DEMO_URL = 'https://flowbite.s3.amazonaws.com/docs/';

const outputDir = mkdtempSync(join(tmpdir(), 'lm_web_libraries_'));
collectLibraries(WEB_DIR, outputDir);
after(() => rmSync(outputDir, { recursive: true, force: true }));

const listFiles = (dir) =>
    readdirSync(dir, { recursive: true, withFileTypes: true })
        .filter((entry) => entry.isFile())
        .map((entry) => join(entry.parentPath, entry.name));

const readWebFile = (path) => readFileSync(join(WEB_DIR, path), 'utf8');

function cssAddresses(cssFile) {
    const css = readFileSync(cssFile, 'utf8');
    return [...css.matchAll(/url\(\s*["']?([^"')]+)/g)].map(([, address]) => address);
}

test('chaque /lib/ cité par une page est une copie d’un paquet figé', () => {
    const files = PAGE_DIRS.flatMap((dir) => listFiles(join(WEB_DIR, dir)));
    const references = files.flatMap((file) =>
        [...readFileSync(file, 'utf8').matchAll(LIBRARY_REFERENCE_PATTERN)].map(([, path]) => path),
    );
    assert.ok(references.length >= 10, `références trouvées : ${references.length}`);
    for (const path of references) {
        assert.ok(existsSync(join(outputDir, path)), `/lib/${path} n’est pas copié`);
    }
});

test('les feuilles copiées ne demandent rien à l’extérieur et leurs fichiers suivent', () => {
    const sheets = listFiles(outputDir).filter((file) => file.endsWith('.css'));
    assert.ok(sheets.length > 0);
    for (const sheet of sheets) {
        for (const address of cssAddresses(sheet)) {
            if (address.startsWith('data:') || address.startsWith(UNUSED_DEMO_URL)) continue;
            // SVG en ligne : ses url(#id) visent le document lui-même.
            if (address.startsWith('#') || address.startsWith('%23')) continue;
            assert.doesNotMatch(address, /^(https?:)?\/\//, `${sheet} : ${address}`);
            assert.ok(existsSync(join(dirname(sheet), address)), `${sheet} : ${address} manque`);
        }
    }
});

test('Apache sert /lib/ hors du code, avec un cache d’un an', () => {
    const config = readWebFile('container/web-libraries.conf');
    assert.match(config, /^Alias \/lib\/ \/var\/www\/lib\/$/m);
    assert.match(config, /Header set Cache-Control "public, max-age=31536000, immutable"/);
    const containerfile = readWebFile('Containerfile');
    assert.match(containerfile, /COPY --from=libraries \/build\/lib \/var\/www\/lib/);
    assert.match(containerfile, /COPY container\/web-libraries\.conf \/etc\/apache2\/conf-enabled\//);
});
