import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

// Le jeton reste dans la session PHP (HttpOnly) : la vue des dépendances ne doit pas l'écrire
// dans son JavaScript, et ses appels passent par le proxy PHP côté serveur.
test("dependance_module n'expose pas le jeton dans son JavaScript", () => {
    const view = readFileSync(
        new URL('../views/dashboard/curriculum/module_dependencies/view.php', import.meta.url),
        'utf8'
    );
    const modal = readFileSync(
        new URL('../scripts/dependance_module/modal.js', import.meta.url),
        'utf8'
    );

    assert.doesNotMatch(view, /\bconst\s+token\b/);
    assert.doesNotMatch(modal, /Authorization/);
});
