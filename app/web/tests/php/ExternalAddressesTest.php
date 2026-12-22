<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

// Aucune bibliothèque ne vient d'un CDN : les pages n'ont à charger au-dehors que les tuiles
// d'OpenStreetMap et, avec une clé, Google Maps.

/** Les hôtes qu'un fichier de app/web/ peut citer : des liens, des noms XML et les cartes. */
const CITED_HOSTS = [
    'github.com', 'www.univ-smb.fr', 'cas-uds.grenet.fr', 'learnagement.local.univ-savoie.fr',
    'relative.invalid', 'www.w3.org', 'tile.openstreetmap.org', 'www.openstreetmap.org',
    'maps.googleapis.com', 'www.cnil.fr', 'www.defenseurdesdroits.fr',
];
const GOOGLE_MAPS_SCRIPT = 'https://maps.googleapis.com/maps/api/js?';
const CONTENT_POLICY_SOURCES = [
    'https://*.googleapis.com', 'https://*.gstatic.com', 'https://fonts.googleapis.com',
    'https://fonts.gstatic.com', 'https://maps.googleapis.com', 'https://tile.openstreetmap.org',
];
/** Ce qui fait charger une adresse : script, image, feuille, url(), import. */
const LOADING_PATTERNS = [
    '~<(?:script|img|iframe|source)\b[^>]*?\ssrc\s*=\s*["\']\s*((?:https?:)?//[^"\'\s>]+)~i',
    '~<link\b[^>]*?\shref\s*=\s*["\']\s*((?:https?:)?//[^"\'\s>]+)~i',
    '~url\(\s*["\']?\s*((?:https?:)?//[^"\'\s)]+)~i',
    '~(?:@import\s+|\bfrom\s+|\bimport\s*\(\s*)["\']((?:https?:)?//[^"\'\s]+)~i',
];

/** @return iterable<string, string> chemin relatif et contenu des sources servies */
function webSources(): iterable
{
    $webDir = dirname(__DIR__, 2);
    $skipped = ['vendor', 'node_modules', 'tests', 'tools'];
    $filter = static fn (SplFileInfo $file): bool => !in_array($file->getFilename(), $skipped, true);
    $directory = new RecursiveDirectoryIterator($webDir, FilesystemIterator::SKIP_DOTS);
    $files = new RecursiveIteratorIterator(new RecursiveCallbackFilterIterator($directory, $filter));
    foreach ($files as $file) {
        if (preg_match('~\.(php|js|mjs|css|html|conf|svg)$~', $file->getFilename()) === 1) {
            yield substr($file->getPathname(), strlen($webDir) + 1)
                => (string) file_get_contents($file->getPathname());
        }
    }
}

/** @return list<string> les adresses extérieures que ce fichier fait charger */
function loadedAddresses(string $content): array
{
    $addresses = [];
    foreach (LOADING_PATTERNS as $pattern) {
        preg_match_all($pattern, $content, $matches);
        $addresses = array_merge($addresses, $matches[1]);
    }
    return $addresses;
}

registerTest('external: a CDN address is seen, however it is loaded', function (): void {
    $loads = [
        '<script src="https://cdn.example.invalid/a.js"></script>',
        "<link rel=\"stylesheet\"\n href='//cdn.example.invalid/a.css'>",
        '.a { background: url(https://cdn.example.invalid/a.png); }',
        "import chart from 'https://cdn.example.invalid/a.js';",
        "@import 'https://cdn.example.invalid/a.css';",
    ];
    foreach ($loads as $load) {
        assertSame(1, count(loadedAddresses($load)), $load);
    }
});

registerTest('external: no file of the web loads from a CDN', function (): void {
    foreach (webSources() as $path => $content) {
        foreach (loadedAddresses($content) as $address) {
            assertTrue(str_starts_with($address, GOOGLE_MAPS_SCRIPT), "{$path} charge {$address}");
        }
        preg_match_all('~https?://([a-z0-9.-]+\.[a-z]{2,})~i', $content, $matches);
        $isVirtualHost = str_ends_with($path, '.conf');
        foreach ($matches[1] as $host) {
            $isAllowed = in_array($host, CITED_HOSTS, true)
                || ($isVirtualHost && in_array("https://{$host}", CONTENT_POLICY_SOURCES, true));
            assertTrue($isAllowed, "{$path} cite {$host}");
        }
    }
});

registerTest('external: the content policy allows the maps and nothing else', function (): void {
    foreach (['apache.conf', 'ssl.conf'] as $virtualHost) {
        $config = (string) file_get_contents(dirname(__DIR__, 2) . "/container/{$virtualHost}");
        assertSame(1, preg_match('~Content-Security-Policy[^"]*"([^"]+)"~', $config, $policy));
        preg_match_all('~https?://[^\s;]+~', $policy[1], $sources);
        $cited = array_values(array_unique($sources[0]));
        sort($cited);
        assertSame(CONTENT_POLICY_SOURCES, $cited, $virtualHost);
    }
});

registerTest('external: Google Maps is only asked for when the instance has a key', function (): void {
    foreach (['' => false, 'cle-fictive' => true] as $key => $isLoaded) {
        $env = ['GOOGLE_MAPS_API_KEY' => $key];
        $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php', $env);
        try {
            $page = httpRequest($web['base'] . '/dashboard/mobility-map_open');
            assertSame(200, $page['status']);
            assertStringContains('/lib/leaflet@', $page['body']);
            assertSame($isLoaded, str_contains($page['body'], 'maps.googleapis.com'), "clé « {$key} »");
        } finally {
            stopWeb($web);
        }
    }
});
