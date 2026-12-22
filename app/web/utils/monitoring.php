<?php

declare(strict_types=1);

const MONITORING_EMAIL_PATTERN = '/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/';
const MONITORING_BEARER_PATTERN = '/\bBearer\s+[A-Za-z0-9\-._~+\/]+=*/i';
const MONITORING_SENSITIVE_KEYS = [
    'authorization',
    'cookie',
    'cookies',
    'email',
    'jwt',
    'login',
    'mail',
    'password',
    'passwd',
    'secret',
    'session',
    'set-cookie',
    'token',
    'access_token',
    'refresh_token',
    'username',
    'x-api-key',
    'x-internal-token',
];

function monitoring_scrub_text(string $text): string
{
    $cleaned = preg_replace(MONITORING_EMAIL_PATTERN, '[email]', $text) ?? $text;
    return preg_replace(MONITORING_BEARER_PATTERN, 'Bearer [filtered]', $cleaned) ?? $cleaned;
}

/**
 * @param mixed $value
 * @return mixed
 */
function monitoring_scrub_value(mixed $value, ?string $key = null): mixed
{
    if ($key !== null && in_array(strtolower($key), MONITORING_SENSITIVE_KEYS, true)) {
        return '[filtered]';
    }
    if (is_string($value)) {
        return monitoring_scrub_text($value);
    }
    if (is_array($value)) {
        $result = [];
        foreach ($value as $k => $v) {
            $result[$k] = monitoring_scrub_value($v, is_string($k) ? $k : null);
        }
        return $result;
    }
    return $value;
}

/**
 * @param array<string, mixed> $event
 * @return array<string, mixed>
 */
function monitoring_scrub_event(array $event): array
{
    if (isset($event['request']) && is_array($event['request'])) {
        unset($event['request']['data'], $event['request']['cookies'], $event['request']['query_string']);
        if (isset($event['request']['url']) && is_string($event['request']['url'])) {
            $path = explode('?', $event['request']['url'], 2)[0];
            $event['request']['url'] = monitoring_scrub_text($path);
        }
        if (isset($event['request']['headers']) && is_array($event['request']['headers'])) {
            $event['request']['headers'] = monitoring_scrub_value($event['request']['headers']);
        }
    }
    if (isset($event['user']) && is_array($event['user'])) {
        $userId = $event['user']['id'] ?? null;
        if ($userId !== null) {
            $event['user'] = ['id' => $userId];
        } else {
            unset($event['user']);
        }
    }
    foreach (['message', 'exception', 'extra', 'contexts', 'tags'] as $field) {
        if (isset($event[$field])) {
            $event[$field] = monitoring_scrub_value($event[$field]);
        }
    }
    return $event;
}

/**
 * @return array{endpoint: string, publicKey: string}|null
 */
function monitoring_parse_dsn(string $dsn): ?array
{
    $trimmed = trim($dsn);
    if ($trimmed === '') {
        return null;
    }
    $parts = parse_url($trimmed);
    if (!is_array($parts) || empty($parts['scheme']) || empty($parts['host']) || empty($parts['user']) || empty($parts['path'])) {
        return null;
    }
    // Le dernier segment est le projet ; ce qui le précède, le chemin où GlitchTip est servi
    $segments = array_values(array_filter(explode('/', $parts['path']), static fn(string $part): bool => $part !== ''));
    $projectId = array_pop($segments);
    if ($projectId === null) {
        return null;
    }
    $origin = $parts['scheme'] . '://' . $parts['host'] . (isset($parts['port']) ? ':' . $parts['port'] : '');
    $prefix = implode('', array_map(static fn(string $part): string => '/' . $part, $segments));
    $endpoint = sprintf('%s%s/api/%s/store/', $origin, $prefix, $projectId);
    return ['endpoint' => $endpoint, 'publicKey' => $parts['user']];
}

function monitoring_capture_exception(Throwable $exception, ?string $dsn = null): bool
{
    $rawDsn = $dsn ?? (string) (getenv('MONITORING_DSN') ?: '');
    $parsed = monitoring_parse_dsn($rawDsn);
    if ($parsed === null || !function_exists('curl_init')) {
        return false;
    }
    $event = monitoring_scrub_event([
        'event_id' => bin2hex(random_bytes(16)),
        'timestamp' => gmdate('Y-m-d\TH:i:s\Z'),
        'platform' => 'php',
        'environment' => (string) (getenv('ENV') ?: 'dev'),
        'level' => 'error',
        'exception' => [
            'values' => [[
                'type' => get_class($exception),
                'value' => $exception->getMessage(),
            ]],
        ],
        'request' => [
            'method' => $_SERVER['REQUEST_METHOD'] ?? 'GET',
            'url' => $_SERVER['REQUEST_URI'] ?? '/',
        ],
        'user' => isset($_SESSION['user']['id']) ? ['id' => $_SESSION['user']['id']] : null,
    ]);
    $payload = json_encode($event, JSON_UNESCAPED_SLASHES);
    if ($payload === false) {
        return false;
    }
    $ch = curl_init($parsed['endpoint']);
    if ($ch === false) {
        return false;
    }
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $payload,
        CURLOPT_HTTPHEADER => [
            'Content-Type: application/json',
            'X-Sentry-Auth: Sentry sentry_version=7, sentry_key=' . $parsed['publicKey'],
        ],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 1,
    ]);
    curl_exec($ch);
    curl_close($ch);
    return true;
}

function monitoring_init(): bool
{
    $rawDsn = (string) (getenv('MONITORING_DSN') ?: '');
    if (monitoring_parse_dsn($rawDsn) === null) {
        return false;
    }
    $previousHandler = set_exception_handler(function (Throwable $exception) use (&$previousHandler): void {
        monitoring_capture_exception($exception);
        if (is_callable($previousHandler)) {
            $previousHandler($exception);
        }
    });
    return true;
}
