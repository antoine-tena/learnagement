// La fenêtre Street View des cartes de mobilité : son script est chargé avant la fenêtre.
// pnpm --dir app/web test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const SCRIPT = readFileSync(new URL('../theme/mobility-map-streetview/ui.js', import.meta.url), 'utf8');

/** Une page dont les éléments n'existent qu'une fois `parse()` appelé, comme dans le navigateur. */
function loadScript() {
    const listeners = [];
    const active = new Set(['active']);
    const modal = { id: 'streetViewModal', classList: { remove: (name) => active.delete(name) } };
    let isParsed = false;
    const window = {};
    const document = {
        getElementById: (id) => (isParsed && id === modal.id ? modal : null),
        addEventListener: (type, listener) => listeners.push({ type, listener }),
    };
    runInNewContext(SCRIPT, { window, document });
    return {
        isModalOpen: () => active.has('active'),
        parse: () => {
            isParsed = true;
        },
        click: (target) => listeners.forEach(({ type, listener }) => type === 'click' && listener({ target })),
        modal,
    };
}

// [REGRESSION-TEST] T-79 : « Cannot read properties of null » à l'ouverture de la carte
test('le script se charge avant que la fenêtre existe', () => {
    assert.doesNotThrow(() => loadScript());
});

test('un clic sur le fond ferme la fenêtre, pas un clic à l’intérieur', () => {
    const page = loadScript();
    page.parse();

    page.click({ id: 'streetViewTitle' });
    assert.equal(page.isModalOpen(), true);

    page.click(page.modal);
    assert.equal(page.isModalOpen(), false);
});
