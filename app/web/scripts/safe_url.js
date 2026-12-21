// Une adresse venue des données, avant de la poser dans href ou src : `javascript:` et les autres
// schémas exécutables sont écartés. L'échappement HTML reste à faire ensuite.
const WEB_PROTOCOLS = ['http:', 'https:'];

export function safeWebUrl(value) {
    const address = String(value ?? '');
    try {
        const { protocol } = new URL(address, 'https://relative.invalid/');
        return WEB_PROTOCOLS.includes(protocol) ? address : '';
    } catch {
        return '';
    }
}
