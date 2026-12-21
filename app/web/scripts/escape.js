// Tout texte venu des données passe par là avant d'entrer dans du HTML écrit en JavaScript. Chargé
// dans l'en-tête de chaque page (views/layouts/global.php) ; ESLint refuse le reste
// (tools/eslint/escaped-html.js).
const HTML_ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

globalThis.escapeHtml = function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, (character) => HTML_ENTITIES[character]);
};

// Du HTML construit par l'application, ajouté tel quel : la décision s'écrit ici, à l'appel.
globalThis.rawHtml = function rawHtml(html) {
    return html;
};
