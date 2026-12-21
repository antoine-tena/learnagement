// La règle ESLint refuse toute valeur non échappée dans du HTML écrit en JavaScript, et
// l'affichage d'un module nommé <b>test</b> dans la frise le montre comme du texte.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

import { Linter } from 'eslint';

import { safeWebUrl } from '../scripts/safe_url.js';
import escapedHtml from '../tools/eslint/escaped-html.js';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..');
const HOSTILE_NAME = '<b>test</b>';

function refusals(code) {
    const config = [
        {
            plugins: { learnagement: { rules: { 'escaped-html': escapedHtml } } },
            rules: { 'learnagement/escaped-html': 'error' },
        },
    ];
    return new Linter().verify(code, config).map((message) => message.messageId);
}

test('la règle refuse une valeur non échappée, quelle que soit l’écriture', () => {
    const refused = [
        'element.innerHTML = name;',
        'element.innerHTML += `<li>${name}</li>`;',
        'const card = `<li title="${student.nom}">x</li>`;',
        "const card = '<b>' + name + '</b>';",
        "element.insertAdjacentHTML('beforeend', row);",
        'marker.bindPopup(university.name);',
        'let label = "x"; label = name; element.innerHTML = label;',
        'const row = (name) => name; element.innerHTML = `<p>${row(1)}</p>`;',
        "element.innerHTML = `<p>${tr('greeting', { name: user.name })}</p>`;",
    ];
    for (const code of refused) assert.deepEqual(refusals(code), ['unescaped'], code);
});

test('dans un attribut on…, l’échappement HTML ne suffit pas', () => {
    assert.deepEqual(refusals('const a = `<a onclick="open(\'${escapeHtml(key)}\')">x</a>`;'), ['handler']);
    assert.deepEqual(refusals('const a = `<a onclick="open(${Number(id)}, ${escapeHtml(JSON.stringify(k))})">x</a>`;'), []);
});

test('en tête d’une adresse, le schéma est contrôlé', () => {
    assert.deepEqual(refusals('const a = `<a href="${escapeHtml(site)}">x</a>`;'), ['url']);
    assert.deepEqual(refusals('const a = `<a href="${escapeHtml(safeWebUrl(site))}">x</a>`;'), []);
    assert.equal(safeWebUrl('https://uni.example.invalid/a'), 'https://uni.example.invalid/a');
    assert.equal(safeWebUrl('javascript:alert(1)'), '');
    assert.equal(safeWebUrl(' JavaScript:alert(1)'), '');
    assert.equal(safeWebUrl('data:text/html,x'), '');
});

test('la règle accepte le texte échappé, les nombres et le HTML construit à côté', () => {
    const accepted = [
        "element.innerHTML = '';",
        'element.innerHTML = `<li>${escapeHtml(name)} ${list.length} ${Number(id)}</li>`;',
        'element.innerHTML = rawHtml(icon);',
        'const row = (n) => `<li>${escapeHtml(n)}</li>`; element.innerHTML = `<ul>${names.map(row).join("")}</ul>`;',
        "let html = ''; html += `<p>${escapeHtml(a)}</p>`; element.innerHTML = html;",
        'const url = `/api.php?id=${id}`;',
    ];
    for (const code of accepted) assert.deepEqual(refusals(code), [], code);
});

test('la frise des modules montre <b>test</b> comme du texte', () => {
    const gantt = { config: { types: {} }, templates: {}, init() {}, clearAll() {}, parse() {}, setSizes() {} };
    const page = vm.createContext({
        gantt,
        ganttInitialized: false,
        tr: (key) => key,
        document: { getElementById: () => ({}) },
        ResizeObserver: class {
            observe() {}
        },
    });
    for (const script of ['scripts/escape.js', 'scripts/dependance_module/gantt.js']) {
        vm.runInContext(readFileSync(join(WEB_DIR, script), 'utf8'), page);
    }
    page.updateGanttChart({ data: [{ text: HOSTILE_NAME, type: HOSTILE_NAME, code_module: HOSTILE_NAME }] });

    const [column] = gantt.config.columns;
    const shown = [
        column.template({ is_group: true, text: HOSTILE_NAME }),
        column.template({ code_module: HOSTILE_NAME, type: HOSTILE_NAME }),
        gantt.templates.task_text(null, null, { text: HOSTILE_NAME }),
    ];
    for (const html of shown) {
        assert.ok(!html.includes(HOSTILE_NAME), html);
        assert.ok(html.includes('&lt;b&gt;test&lt;/b&gt;'), html);
    }
});
