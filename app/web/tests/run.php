<?php

declare(strict_types=1);

$passed = 0;
$failed = 0;
$tests = [];

function registerTest(string $name, callable $fn): void
{
    global $tests;
    $tests[] = ['name' => $name, 'fn' => $fn];
}

function assertTrue(bool $condition, string $message = 'Expected true'): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function assertFalse(bool $condition, string $message = 'Expected false'): void
{
    if ($condition) {
        throw new RuntimeException($message);
    }
}

function assertSame(mixed $expected, mixed $actual, string $message = ''): void
{
    if ($expected !== $actual) {
        $prefix = $message !== '' ? $message . ': ' : '';
        throw new RuntimeException(
            $prefix . 'Expected ' . var_export($expected, true) . ', got ' . var_export($actual, true)
        );
    }
}

function assertStringContains(string $needle, string $haystack, string $message = ''): void
{
    if (!str_contains($haystack, $needle)) {
        $prefix = $message !== '' ? $message . ': ' : '';
        throw new RuntimeException($prefix . "Expected '{$needle}' in '{$haystack}'");
    }
}

function assertThrows(string $expectedClass, callable $fn, string $message = ''): void
{
    try {
        $fn();
    } catch (Throwable $e) {
        if ($e instanceof $expectedClass) {
            return;
        }
        throw new RuntimeException(
            ($message !== '' ? $message . ': ' : '')
            . "Expected {$expectedClass}, got " . get_class($e) . ': ' . $e->getMessage()
        );
    }
    throw new RuntimeException(($message !== '' ? $message . ': ' : '') . "Expected {$expectedClass} to be thrown");
}

function pickFreePort(): int
{
    $sock = stream_socket_server('tcp://127.0.0.1:0', $errno, $errstr);
    if ($sock === false) {
        throw new RuntimeException("Cannot allocate free port: {$errstr}");
    }
    $name = stream_socket_get_name($sock, false);
    fclose($sock);
    $parts = explode(':', (string)$name);
    return (int)end($parts);
}

/**
 * @param array<string, string> $env
 * @return array{proc: resource, port: int}
 */
function startPhpServer(string $docRoot, ?string $routerScript = null, array $env = []): array
{
    $port = pickFreePort();
    $cmd = ['php', '-S', "127.0.0.1:{$port}", '-t', $docRoot];
    if ($routerScript !== null) {
        $cmd[] = $routerScript;
    }
    $mergedEnv = array_merge($_ENV, getenv(), $env);
    $proc = proc_open(
        $cmd,
        [0 => ['pipe', 'r'], 1 => ['file', '/dev/null', 'w'], 2 => ['file', '/dev/null', 'w']],
        $pipes,
        $docRoot,
        $mergedEnv
    );
    if (!is_resource($proc)) {
        throw new RuntimeException('Failed to start php -S');
    }
    fclose($pipes[0]);

    $deadline = microtime(true) + 5.0;
    while (microtime(true) < $deadline) {
        $conn = @fsockopen('127.0.0.1', $port, $errno, $errstr, 0.1);
        if ($conn !== false) {
            fclose($conn);
            return ['proc' => $proc, 'port' => $port];
        }
        usleep(50_000);
    }
    proc_terminate($proc);
    proc_close($proc);
    throw new RuntimeException('Timed out waiting for php -S');
}

/**
 * @param array<int, string> $headers
 * @return array{status: int, headers: array<string, string>, body: string}
 */
function httpRequest(string $url, string $method = 'GET', array $headers = [], ?string $body = null): array
{
    $ch = curl_init($url);
    $respHeaders = [];
    curl_setopt_array($ch, [
        CURLOPT_CUSTOMREQUEST => $method,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_HTTPHEADER => $headers,
        CURLOPT_HEADERFUNCTION => static function ($ch, string $line) use (&$respHeaders): int {
            $parts = explode(':', $line, 2);
            if (count($parts) === 2) {
                $respHeaders[strtolower(trim($parts[0]))] = trim($parts[1]);
            }
            return strlen($line);
        },
    ]);
    if ($body !== null) {
        curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    }
    $respBody = curl_exec($ch);
    $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    unset($ch);
    return ['status' => $status, 'headers' => $respHeaders, 'body' => (string)$respBody];
}

/**
 * @param array<string, string> $env
 * @return array{exit: int, stdout: string, stderr: string}
 */
function runPhpCode(string $code, array $env = []): array
{
    $webDir = dirname(__DIR__);
    $mergedEnv = array_merge($_ENV, getenv(), $env);
    $proc = proc_open(
        ['php', '-r', $code],
        [0 => ['pipe', 'r'], 1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
        $pipes,
        $webDir,
        $mergedEnv
    );
    if (!is_resource($proc)) {
        throw new RuntimeException('Failed to spawn php');
    }
    fclose($pipes[0]);
    $stdout = (string)stream_get_contents($pipes[1]);
    $stderr = (string)stream_get_contents($pipes[2]);
    fclose($pipes[1]);
    fclose($pipes[2]);
    $exit = proc_close($proc);
    return ['exit' => $exit, 'stdout' => $stdout, 'stderr' => $stderr];
}

$files = glob(__DIR__ . '/php/*Test.php') ?: [];
sort($files);
foreach ($files as $file) {
    require_once $file;
}

foreach ($tests as $test) {
    try {
        ($test['fn'])();
        $passed++;
        echo "PASS {$test['name']}\n";
    } catch (Throwable $e) {
        $failed++;
        fwrite(STDERR, "FAIL {$test['name']}: {$e->getMessage()}\n");
    }
}

echo "\nPHP tests: {$passed} passed, {$failed} failed\n";
exit($failed > 0 ? 1 : 0);
