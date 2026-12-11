<?php

declare(strict_types=1);

registerTest('Router generates URLs, extracts params, and redirects unknown routes to 404', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/router.php';

        class TestRouter extends Router {
            public string $redirectedTo = '';
            public function redirect(string $name, array $params = [], array $query = []): void {
                $this->redirectedTo = $name;
            }
        }

        $_SERVER['HTTPS'] = 'off';
        $_SERVER['HTTP_HOST'] = 'learnagement.local:8080';

        $router = new TestRouter('/app');
        $matched = null;
        $router->get('/modules/:id', 'module-detail', function (array $params) use (&$matched): void {
            $matched = $params;
        });
        $router->get('/404', '404', function (): void {});

        $url = $router->href('module-detail', ['id' => '42'], ['tab' => 'notes']);

        $_SERVER['REQUEST_METHOD'] = 'GET';
        $_SERVER['REQUEST_URI'] = '/app/modules/42?tab=notes';
        $router->run();

        $_SERVER['REQUEST_URI'] = '/app/does-not-exist';
        $router->run();

        echo json_encode([
            'url' => $url,
            'matched' => $matched,
            'not_found_redirect' => $router->redirectedTo,
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertSame('http://learnagement.local:8080/app/modules/42?tab=notes', $data['url']);
    assertSame(['id' => '42'], $data['matched']);
    assertSame('404', $data['not_found_redirect']);
});

registerTest('Router href throws on unknown route or missing route param', function (): void {
    require_once dirname(__DIR__, 2) . '/utils/router.php';
    $_SERVER['HTTP_HOST'] = 'localhost';
    $router = new Router();
    $router->get('/users/:id', 'user-show', static function (): void {});

    assertThrows(Exception::class, static fn () => $router->href('missing'));
    assertThrows(InvalidArgumentException::class, static fn () => $router->href('user-show'));
});

registerTest('endpoint python_endpoint handles 200, 401, 403, and 500 responses', function (): void {
    $mockScript = tempnam(sys_get_temp_dir(), 'lm_mock_api_');
    assertTrue($mockScript !== false);
    file_put_contents($mockScript, <<<'PHP'
<?php
$uri = $_SERVER['REQUEST_URI'] ?? '/';
header('Content-Type: application/json');
if (str_starts_with($uri, '/ok')) {
    echo json_encode([['id' => 1, 'nom' => 'Algo']]);
} elseif (str_starts_with($uri, '/unauth')) {
    http_response_code(401);
    echo json_encode(['detail' => 'Invalid token']);
} elseif (str_starts_with($uri, '/forbidden')) {
    http_response_code(403);
    echo json_encode(['detail' => 'Forbidden']);
} else {
    http_response_code(500);
    echo json_encode(['detail' => 'Server error']);
}
PHP);

    $webDir = dirname(__DIR__, 2);
    $server = startPhpServer(sys_get_temp_dir(), $mockScript);
    try {
        $res = runPhpCode(<<<'PHP'
            require 'vendor/autoload.php';
            require 'utils/endpoint.php';
            $ok = python_endpoint('GET', '/ok', null, 'tok');
            $forbidden = python_endpoint('GET', '/forbidden', null, 'tok');
            $unauthMsg = null;
            try {
                python_endpoint('GET', '/unauth', null, 'tok');
            } catch (Exception $e) {
                $unauthMsg = $e->getMessage();
            }
            $errMsg = null;
            try {
                python_endpoint('GET', '/boom', null, 'tok');
            } catch (Exception $e) {
                $errMsg = $e->getMessage();
            }
            echo "\n" . json_encode([
                'ok' => $ok,
                'forbidden' => $forbidden,
                'unauth' => $unauthMsg,
                'err' => $errMsg,
            ]);
        PHP, [
            'INSTANCE_PROTOCOL' => 'http',
            'BACKEND_PYTHON_DOCKER_URL' => '127.0.0.1',
            'BACKEND_PYTHON_DOCKER_PORT' => (string)$server['port'],
            'DOCKER_SSL_INTERNAL_DIR' => '/tmp',
            'INTERNAL_PROXY_SECRET' => 'test-secret',
        ]);
        assertSame(0, $res['exit'], $res['stderr']);
        $lines = array_values(array_filter(explode("\n", trim($res['stdout']))));
        $data = json_decode((string)end($lines), true);
        assertSame([['id' => 1, 'nom' => 'Algo']], $data['ok']);
        assertSame([], $data['forbidden']);
        assertSame('Invalid or expired token', $data['unauth']);
        assertSame('HTTP error: 500', $data['err']);
    } finally {
        proc_terminate($server['proc']);
        proc_close($server['proc']);
        @unlink($mockScript);
    }
});
