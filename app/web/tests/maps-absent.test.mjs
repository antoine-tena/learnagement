// Sans Google Maps (pas de clé, ou hors ligne), les fiches des universités disent qu'il n'y a ni
// photo ni vue de rue, sans lever d'erreur.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const PLACES_SCRIPT = readFileSync(new URL('../theme/mobility-map-streetview/places.js', import.meta.url), 'utf8');

test('sans Google Maps, ni photo ni vue de rue, et aucune erreur', async () => {
    const window = {};
    runInNewContext(PLACES_SCRIPT, { window });
    const university = { name: 'Université fictive', country: 'Nulle part', latitude: '0', longitude: '0' };
    const found = await window.findPlaceByUniversity(university);
    assert.equal(found.photos.length, 0);
    assert.equal(found.status, 'UNAVAILABLE');
    assert.equal(await window.findStreetViewPosition(university), null);
});

// ui.js est chargé avant le contenu de la page : la fenêtre Street View n'existe pas encore.
test('la fiche se charge avant la page, et un clic à côté ferme la vue de rue', () => {
    const script = readFileSync(new URL('../theme/mobility-map-streetview/ui.js', import.meta.url), 'utf8');
    const removed = [];
    const clickListeners = [];
    const modal = { classList: { remove: (name) => removed.push(name) } };
    const document = {
        getElementById: () => null,
        addEventListener: (type, listener) => clickListeners.push(listener),
    };
    runInNewContext(script, { window: {}, document });
    assert.equal(clickListeners.length, 1);
    document.getElementById = () => modal;
    clickListeners[0]({ target: { id: 'ailleurs' } });
    clickListeners[0]({ target: { id: 'streetViewModal' } });
    assert.deepEqual(removed, ['active']);
});
