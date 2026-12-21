// Le choix de langue passe d'un front à l'autre par le cookie `lnm_lang` : un vrai en-tête
// Set-Cookie de PHP est lu par Next.js, et le cookie écrit par Next.js est lu par PHP.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const NEXT_DIR = join(WEB_DIR, '..', '..', 'lab', 'javascript', 'nextjs');
const RUN_PHP = join(WEB_DIR, 'tools', 'run.sh');

// lib/i18n.ts importe ses dictionnaires par l'alias « @/ » de Next.js, que Node ne connaît pas.
registerHooks({
    resolve(specifier, context, nextResolve) {
        if (!specifier.startsWith('@/')) return nextResolve(specifier, context);
        return { url: pathToFileURL(join(NEXT_DIR, specifier.slice(2))).href, shortCircuit: true };
    },
    load(url, context, nextLoad) {
        if (!url.startsWith(pathToFileURL(NEXT_DIR).href) || !url.endsWith('.json')) return nextLoad(url, context);
        const source = `export default ${readFileSync(fileURLToPath(url), 'utf8')};`;
        return { format: 'module', source, shortCircuit: true };
    },
});

const { buildLocaleCookie, readLocaleFromCookieString } = await import(
    pathToFileURL(join(NEXT_DIR, 'lib', 'i18n.ts')).href
);

// Sert utils/i18n.php avec le serveur intégré de PHP (le seul à produire de vrais en-têtes) :
// /lang?lang=… pose le cookie, toute autre adresse rend la langue détectée.
function requestPhp(path, cookie) {
    const router = [
        "<?php require getcwd() . '/utils/i18n.php';",
        "if (str_starts_with($_SERVER['REQUEST_URI'], '/lang')) { i18n_set_locale($_GET['lang']); }",
        'else { echo i18n_get_locale(); }',
    ].join('\n');
    const code = `
        $router = tempnam('/tmp', 'router');
        file_put_contents($router, base64_decode('${Buffer.from(router).toString('base64')}'));
        $output = [2 => ['file', '/dev/null', 'w']];
        $server = proc_open([PHP_BINARY, '-S', '127.0.0.1:8765', $router], $output, $pipes);
        $context = stream_context_create(['http' => ['header' => 'Cookie: ${cookie}']]);
        for ($attempt = 0; $attempt < 100; $attempt++) {
            $stream = @fopen('http://127.0.0.1:8765${path}', 'r', false, $context);
            if ($stream !== false) {
                break;
            }
            usleep(50000);
        }
        $headers = stream_get_meta_data($stream)['wrapper_data'];
        echo json_encode(['body' => stream_get_contents($stream), 'headers' => $headers]);
        proc_terminate($server);
        unlink($router);
    `;
    return JSON.parse(execFileSync(RUN_PHP, ['php', '-r', code], { encoding: 'utf8' }));
}

function parseCookie(header) {
    const [pair, ...attributes] = header.split(';').map((part) => part.trim());
    const [name, value] = pair.split('=');
    const scope = Object.fromEntries(
        attributes.map((attribute) => {
            const [key, setting = ''] = attribute.split('=');
            return [key.toLowerCase(), setting.toLowerCase()];
        })
    );
    return { name, value, scope };
}

test('PHP et Next.js écrivent le même cookie, de même portée, lisible par l’autre', () => {
    for (const locale of ['en', 'fr']) {
        const { headers } = requestPhp(`/lang?lang=${locale}`, 'none=1');
        const phpHeader = headers.find((header) => header.startsWith('Set-Cookie: ')).slice('Set-Cookie: '.length);
        const fromPhp = parseCookie(phpHeader);
        const fromNext = parseCookie(buildLocaleCookie(locale));

        assert.equal(fromNext.name, fromPhp.name);
        assert.equal(fromNext.value, fromPhp.value);
        for (const attribute of ['path', 'samesite', 'max-age']) {
            assert.equal(fromNext.scope[attribute], fromPhp.scope[attribute], attribute);
        }
        // Sans Domain, le cookie reste à l'hôte des deux fronts ; sans HttpOnly, Next.js le lit.
        for (const scope of [fromPhp.scope, fromNext.scope]) {
            assert.equal('domain' in scope, false);
            assert.equal('httponly' in scope, false);
        }

        assert.equal(readLocaleFromCookieString(`${fromPhp.name}=${fromPhp.value}`), locale);
        assert.equal(requestPhp('/', `${fromNext.name}=${fromNext.value}`).body, locale);
    }
});
