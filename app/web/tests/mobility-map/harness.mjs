// Charge le script d'une page de carte de mobilité dans Node, avec un DOM, Leaflet et fetch
// simulés, puis écrit sur la sortie ce que la page a fait (appels, marqueurs, éléments cachés).
// Usage : node harness.mjs <page PHP, depuis web/> <scénario> [mode : student|public]
// Scénarios : student, anonymous, ou un de SCENARIO_RESPONSES (fixtures.mjs).
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

import {
    API_RESPONSES,
    AUTH_FREE_PATHS,
    INITIAL_VALUES,
    SCENARIO_RESPONSES,
} from './fixtures.mjs';

const WEB_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const [pagePath, scenario, mode = 'student'] = process.argv.slice(2);
const isAnonymous = scenario === 'anonymous';
const isPublic = mode === 'public';

function resolvePublicBlocks(source, publicMode) {
    const inactiveBlock = publicMode
        ? /<\?php\s+if\s*\(\s*!\$isPublic\s*\)\s*:\s*\?>[\s\S]*?<\?php\s+endif;\s*\?>/g
        : /<\?php\s+if\s*\(\s*\$isPublic\s*\)\s*:\s*\?>[\s\S]*?<\?php\s+endif;\s*\?>/g;
    return source.replace(inactiveBlock, '');
}

const rawHtml = readFileSync(join(WEB_DIR, pagePath), 'utf8').replace(/<!--[\s\S]*?-->/g, '');
const pageHtml = resolvePublicBlocks(rawHtml, isPublic);
const elementIds = [...pageHtml.matchAll(/\sid="([^"]+)"/g)].map((match) => match[1]);
const initiallyHiddenIds = new Set(
    [...pageHtml.matchAll(/\sid="([^"]+)"[^>]*class="[^"]*\bhidden\b/g)].map((match) => match[1])
);
const scriptSrc = pageHtml.match(/<script type="module"[^>]*src="([^"]+)"/)[1];

function fakeElement(id) {
    const classes = new Set(initiallyHiddenIds.has(id) ? ['hidden'] : []);
    return {
        value: INITIAL_VALUES[id] ?? '',
        innerText: '',
        innerHTML: '',
        classList: {
            add: (name) => classes.add(name),
            remove: (name) => classes.delete(name),
            contains: (name) => classes.has(name),
        },
    };
}

const elements = new Map(elementIds.map((id) => [id, fakeElement(id)]));
const apiCalls = [];
const markerPositions = [];

// Le motif de chemin accepté par api.php.
const API_PATH_PATTERN = /^\/[a-zA-Z0-9_\-/]{1,255}$/;
const API_QUERY_KEY_PATTERN = /^[a-zA-Z0-9_]{1,64}$/;
let quotaAnneeScolaire = null;

// api.php refuse un chemin hors de son motif, puis le backend reçoit le chemin sans les « / » du
// début et de la fin ; sans connexion, seules les routes anonymes répondent.
function apiAnswer(path, searchParams) {
    if (!API_PATH_PATTERN.test(path)) return { status: 400, body: { error: 'Invalid path' } };
    for (const key of searchParams.keys()) {
        if (key !== 'path' && !API_QUERY_KEY_PATTERN.test(key)) {
            return { status: 400, body: { error: 'Invalid query parameter' } };
        }
    }
    const backendPath = path.replace(/^\/+|\/+$/g, '');
    if (isAnonymous && !AUTH_FREE_PATHS.includes(backendPath)) {
        return { status: 401, body: { detail: 'Not authenticated' } };
    }
    const normalizedPath = backendPath.replace(/^university\/etudiant\/\d+/, 'university/etudiant/ID');
    if (normalizedPath === 'university/etudiant/ID/quota') {
        const anneeScolaire = searchParams.get('annee_scolaire');
        if (!anneeScolaire) return { status: 422, body: { detail: 'Missing annee_scolaire' } };
        quotaAnneeScolaire = anneeScolaire;
    }
    const responses = { ...API_RESPONSES, ...SCENARIO_RESPONSES[scenario] };
    const body = responses[normalizedPath];
    return body === undefined ? { status: 404, body: { detail: 'Not Found' } } : { status: 200, body };
}

globalThis.fetch = async (url, options = {}) => {
    const searchParams = new URL(url, 'http://localhost').searchParams;
    const path = searchParams.get('path');
    const answer = apiAnswer(path, searchParams);
    apiCalls.push(`${options.method ?? 'GET'} ${path} -> ${answer.status}`);
    return { ok: answer.status < 300, status: answer.status, json: async () => answer.body };
};

function fakeMarker(position) {
    const marker = { bindPopup: () => marker, on: () => marker, position };
    return marker;
}

globalThis.L = {
    map: () => ({ setView() { return this; }, invalidateSize: () => undefined, addLayer: () => undefined }),
    tileLayer: () => ({ addTo: () => undefined }),
    markerClusterGroup: () => ({
        clearLayers: () => markerPositions.splice(0),
        addLayer: (marker) => markerPositions.push(marker.position),
    }),
    marker: fakeMarker,
};
globalThis.window = globalThis;
globalThis.window.ENV = { USER_ID: isAnonymous ? '0' : '42' };
globalThis.document = { getElementById: (id) => elements.get(id) ?? null };
globalThis.requestAnimationFrame = () => undefined;
globalThis.setTimeout = () => undefined;
console.log = () => undefined;
console.error = () => undefined;

await import(pathToFileURL(join(WEB_DIR, 'scripts', 'i18n.js')).href);
await import(pathToFileURL(join(WEB_DIR, scriptSrc)).href);

const hiddenElements = [...elements]
    .filter(([, element]) => element.classList.contains('hidden'))
    .map(([id]) => id)
    .sort();
process.stdout.write(JSON.stringify({
    scriptSrc,
    hasFiliereFilter: elements.has('filiereSelect'),
    apiCalls,
    markerPositions,
    hiddenElements,
    wishesCount: elements.get('wishesCount')?.innerText,
    quotaAnneeScolaire,
    quota: {
        filiere: elements.get('quotaFiliereName')?.innerText,
        s8: elements.get('quotaS8Count')?.innerText,
        s9: elements.get('quotaS9Count')?.innerText,
    },
}));
