// Parité exacte des clés FR/EN et validation des clés utilisées dans app/**/*.tsx.
// pnpm --dir lab/javascript/nextjs test
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const NEXT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const APP_DIR = join(NEXT_DIR, 'app');

function flattenMessages(obj, prefix = '') {
    const entries = {};
    for (const [key, value] of Object.entries(obj)) {
        const fullKey = prefix ? `${prefix}.${key}` : key;
        if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
            Object.assign(entries, flattenMessages(value, fullKey));
        } else {
            entries[fullKey] = value;
        }
    }
    return entries;
}

function collectPlaceholders(message) {
    return [...message.matchAll(/\{(\w+)\}/g)].map((match) => match[1]).sort();
}

function listTsxFiles(dir) {
    const files = [];
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
        const fullPath = join(dir, entry.name);
        if (entry.isDirectory()) {
            files.push(...listTsxFiles(fullPath));
        } else if (entry.name.endsWith('.tsx')) {
            files.push(fullPath);
        }
    }
    return files;
}

function loadLocale(code) {
    const raw = readFileSync(join(NEXT_DIR, 'locales', `${code}.json`), 'utf8');
    return flattenMessages(JSON.parse(raw));
}

test('les dictionnaires Next.js fr.json et en.json ont exactement les mêmes clés et placeholders', () => {
    const fr = loadLocale('fr');
    const en = loadLocale('en');
    assert.deepEqual(Object.keys(en).sort(), Object.keys(fr).sort());

    for (const [key, frValue] of Object.entries(fr)) {
        const enValue = en[key];
        assert.equal(typeof frValue, 'string', `fr.${key} doit être une chaîne`);
        assert.equal(typeof enValue, 'string', `en.${key} doit être une chaîne`);
        assert.ok(frValue.trim().length > 0, `fr.${key} ne doit pas être vide`);
        assert.ok(enValue.trim().length > 0, `en.${key} ne doit pas être vide`);
        assert.deepEqual(
            collectPlaceholders(enValue),
            collectPlaceholders(frValue),
            `Placeholders divergents pour ${key}`
        );
    }
});

test('toutes les clés statiques t() utilisées dans app/**/*.tsx existent en FR et EN', () => {
    const fr = loadLocale('fr');
    const en = loadLocale('en');

    for (const file of listTsxFiles(APP_DIR)) {
        const source = readFileSync(file, 'utf8');
        for (const [, key] of source.matchAll(/\bt\(\s*["']([a-z0-9_.]+)["']/g)) {
            assert.ok(key in fr, `Clé manquante dans fr.json (${file}) : ${key}`);
            assert.ok(key in en, `Clé manquante dans en.json (${file}) : ${key}`);
        }
    }
});
