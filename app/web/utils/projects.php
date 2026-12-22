<?php

/**
 * Lit la liste des projets actifs depuis la variable d'environnement PROJECTS_MANIFEST.
 *
 * @return array<int, array{name: string, title: string, roles: array<int, string>}>
 */
function getRegisteredProjects(): array
{
    $raw = getenv('PROJECTS_MANIFEST');
    if (!is_string($raw) || trim($raw) === '') {
        return [];
    }
    $decoded = json_decode($raw, true);
    if (!is_array($decoded)) {
        return [];
    }
    $projects = [];
    foreach ($decoded as $item) {
        if (is_array($item) && !empty($item['name']) && !empty($item['title'])) {
            $projects[] = [
                'name' => (string)$item['name'],
                'title' => (string)$item['title'],
                'roles' => is_array($item['roles'] ?? null) ? array_values($item['roles']) : [],
            ];
        }
    }
    return $projects;
}

/**
 * Projets visibles dans le menu pour l'utilisateur courant.
 *
 * @return array<int, array{name: string, title: string, roles: array<int, string>}>
 */
function getVisibleProjects(?array $user): array
{
    if (!$user || empty($user['type'])) {
        return [];
    }
    $role = (string)$user['type'];
    return array_values(array_filter(
        getRegisteredProjects(),
        static fn(array $project): bool => in_array($role, $project['roles'], true)
    ));
}

/**
 * Construit l'URL d'ouverture d'un projet avec son laissez-passer à usage unique.
 */
function buildProjectUrl(string $projectName, string $passToken): string
{
    $traefikMode = strtolower(trim((string)(getenv('TRAEFIK_MODE') ?: '')));
    $isHttps = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off')
        || $traefikMode === 'local'
        || $traefikMode === 'domain'
        || getenv('ENV') === 'prod';
    $scheme = $isHttps ? 'https' : 'http';
    $domain = getenv('DOMAIN') ?: (getenv('INSTANCE_HOST') ?: 'localhost');
    $port = (string)(getenv('TRAEFIK_HTTPS_PORT') ?: '');
    $portSuffix = $scheme === 'https' && $port !== '' && $port !== '443' ? ':' . $port : '';
    return $scheme . '://' . $projectName . '.' . $domain . $portSuffix . '/?pass=' . urlencode($passToken);
}

/**
 * Vrai si une écriture provient d'une origine tierce ou d'une page d'un projet.
 */
function isCrossOriginProjectWrite(string $origin, string $httpHost): bool
{
    if ($origin === '') {
        return false;
    }
    $originHost = strtolower((string)(parse_url($origin, PHP_URL_HOST) ?? ''));
    if ($originHost === '') {
        return true;
    }
    $requestHost = strtolower(explode(':', $httpHost)[0]);
    if ($requestHost !== '' && $originHost !== $requestHost) {
        return true;
    }
    $firstLabel = explode('.', $originHost)[0];
    foreach (getRegisteredProjects() as $project) {
        if ($project['name'] === $firstLabel) {
            return true;
        }
    }
    return false;
}
