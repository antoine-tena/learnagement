// Traduction des textes affichés par le JavaScript. La page fournit la section `js` de
// locales/<langue>.json, déjà complétée par le français (utils/i18n.php), et charge ce script
// avant les autres. Une clé absente s'affiche telle quelle, comme avec t() en PHP.
globalThis.tr = function tr(key, params = {}) {
    let message = globalThis.__LEARNAGEMENT_I18N__;
    for (const segment of key.split('.')) {
        message = message?.[segment];
    }
    if (typeof message !== 'string') return key;
    return message.replace(/\{(\w+)\}/g, (match, name) => (name in params ? String(params[name]) : match));
};
