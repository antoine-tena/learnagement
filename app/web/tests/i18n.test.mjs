// Socle i18n FR/EN côté PHP : détection, fallback FR, interpolation et sécurité des redirections.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const TESTS_DIR = dirname(fileURLToPath(import.meta.url));
const WEB_DIR = join(TESTS_DIR, '..');
const RUN_PHP = join(WEB_DIR, 'tools', 'run.sh');

function evalPhpJson(code) {
    const wrapped = `require_once 'utils/i18n.php'; ${code}`;
    const stdout = execFileSync(RUN_PHP, ['php', '-r', wrapped], { encoding: 'utf8' });
    return JSON.parse(stdout);
}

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

test('les dictionnaires fr.json et en.json possèdent exactement les mêmes clés', () => {
    const fr = flattenMessages(JSON.parse(readFileSync(join(WEB_DIR, 'locales', 'fr.json'), 'utf8')));
    const en = flattenMessages(JSON.parse(readFileSync(join(WEB_DIR, 'locales', 'en.json'), 'utf8')));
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

function listSources(directory, extension) {
    return readdirSync(join(WEB_DIR, directory), { recursive: true })
        .filter((name) => name.endsWith(extension))
        .map((name) => join(directory, name));
}

function readCatalog(locale) {
    return JSON.parse(readFileSync(join(WEB_DIR, 'locales', `${locale}.json`), 'utf8'));
}

// Une clé est le premier argument de t() ou tr(), ou l'une des deux branches d'un ternaire.
function collectKeys(source, call) {
    const keys = [];
    for (const [, expression] of source.matchAll(new RegExp(`\\b${call}\\(([^{}\\[\\]\n]*)`, 'g'))) {
        for (const [, key] of expression.matchAll(/(?:^|[?:]\s*)'([a-z0-9_]+\.[a-z0-9_.]*[a-z0-9])'/g)) {
            keys.push(key);
        }
    }
    return keys;
}

function assertKeysExist(files, call, section) {
    for (const locale of ['fr', 'en']) {
        const catalog = readCatalog(locale);
        const messages = flattenMessages(section ? catalog[section] : catalog);
        for (const relPath of files) {
            for (const key of collectKeys(readFileSync(join(WEB_DIR, relPath), 'utf8'), call)) {
                assert.ok(key in messages, `Clé manquante dans ${locale}.json (${relPath}) : ${key}`);
            }
        }
    }
}

test('toutes les clés t() des pages PHP existent en FR et EN', () => {
    const files = [
        'index.php',
        ...listSources('views', '.php'),
        ...listSources('components', '.php'),
        ...listSources('utils', '.php').filter((file) => !file.endsWith('i18n.php')),
    ];
    assertKeysExist(files, 't', null);
});

test('toutes les clés tr() du JavaScript existent en FR et EN', () => {
    const files = [...listSources('scripts', '.js'), ...listSources('theme', '.js'), ...listSources('views', '.php')];
    assertKeysExist(files, 'tr', 'js');
});

test('le JavaScript reçoit les textes de la langue choisie, complétés par le français', () => {
    const catalog = evalPhpJson(`
        $_COOKIE['lnm_lang'] = 'en';
        $GLOBALS['__i18n_catalog_cache']['en'] = i18n_load_catalog('en');
        unset($GLOBALS['__i18n_catalog_cache']['en']['js']['calendar']['sun']);
        echo json_encode(i18n_client_catalog());
    `);

    assert.equal(catalog.calendar.mon, 'Mon');
    assert.equal(catalog.calendar.sun, 'Dim');
});

test('détection de la langue : priorité cookie > session > Accept-Language > fr par défaut', () => {
    const results = evalPhpJson(`
        echo json_encode([
            'default' => i18n_detect_locale([], [], ''),
            'cookieWins' => i18n_detect_locale(['lnm_lang' => 'en'], ['lnm_lang' => 'fr'], 'fr-FR'),
            'sessionWins' => i18n_detect_locale([], ['lnm_lang' => 'en'], 'fr-FR'),
            'headerEn' => i18n_detect_locale([], [], 'en-US,en;q=0.9,fr;q=0.8'),
            'headerQuality' => i18n_detect_locale([], [], 'de-DE;q=1.0,fr-FR;q=0.7,en;q=0.9'),
            'invalidCookieFallback' => i18n_detect_locale(['lnm_lang' => 'es'], ['lnm_lang' => 'en'], ''),
            'invalidAllFallback' => i18n_detect_locale(['lnm_lang' => '../etc'], ['lnm_lang' => 'de'], 'ja,zh;q=0.9'),
        ]);
    `);

    assert.equal(results.default, 'fr');
    assert.equal(results.cookieWins, 'en');
    assert.equal(results.sessionWins, 'en');
    assert.equal(results.headerEn, 'en');
    assert.equal(results.headerQuality, 'en');
    assert.equal(results.invalidCookieFallback, 'en');
    assert.equal(results.invalidAllFallback, 'fr');
});

test('t() traduit FR/EN, interpole les paramètres et retombe sur FR puis sur la clé', () => {
    const results = evalPhpJson(`
        $GLOBALS['__i18n_catalog_cache']['fr'] = i18n_load_catalog('fr');
        $GLOBALS['__i18n_catalog_cache']['en'] = i18n_load_catalog('en');
        unset($GLOBALS['__i18n_catalog_cache']['en']['nav']['home']);

        echo json_encode([
            'frLogin' => t('nav.login', [], 'fr'),
            'enLogin' => t('nav.login', [], 'en'),
            'interpolatedFr' => t('errors.password_min_length', ['min' => 8], 'fr'),
            'interpolatedEn' => t('errors.password_min_length', ['min' => 8], 'en'),
            'fallbackToFr' => t('nav.home', [], 'en'),
            'missingKey' => t('unknown.section.key', [], 'en'),
            'invalidLocaleUsesFr' => t('nav.login', [], 'es'),
        ]);
    `);

    assert.equal(results.frLogin, 'Se connecter');
    assert.equal(results.enLogin, 'Log in');
    assert.equal(results.interpolatedFr, 'Le mot de passe doit contenir au moins 8 caractères.');
    assert.equal(results.interpolatedEn, 'Password must contain at least 8 characters.');
    assert.equal(results.fallbackToFr, 'Accueil');
    assert.equal(results.missingKey, 'unknown.section.key');
    assert.equal(results.invalidLocaleUsesFr, 'Se connecter');
});

test('i18n_sanitize_redirect() refuse les redirections externes ou malformées', () => {
    const results = evalPhpJson(`
        echo json_encode([
            'validPath' => i18n_sanitize_redirect('/dashboard?tab=1'),
            'externalHttp' => i18n_sanitize_redirect('https://evil.example/phish'),
            'protocolRelative' => i18n_sanitize_redirect('//evil.example/phish'),
            'crlfInjection' => i18n_sanitize_redirect("/login\\r\\nSet-Cookie: a=b"),
            'empty' => i18n_sanitize_redirect(''),
        ]);
    `);

    assert.equal(results.validPath, '/dashboard?tab=1');
    assert.equal(results.externalHttp, '/');
    assert.equal(results.protocolRelative, '/');
    assert.equal(results.crlfInjection, '/');
    assert.equal(results.empty, '/');
});
