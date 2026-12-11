<?php

declare(strict_types=1);

registerTest('api.php without JWT token refuses with 401 and sends no HTTP request to API', function (): void {
    $backendSocket = stream_socket_server('tcp://127.0.0.1:0', $errno, $errstr);
    assertTrue($backendSocket !== false, "Failed to bind dummy backend socket: {$errstr}");
    $socketName = (string)stream_socket_get_name($backendSocket, false);
    $parts = explode(':', $socketName);
    $backendPort = (string)end($parts);

    $webDir = dirname(__DIR__, 2);
    $server = startPhpServer($webDir, null, [
        'ENV' => 'dev',
        'GLITCHTIP_DSN' => '',
        'INSTANCE_PROTOCOL' => 'http',
        'BACKEND_PYTHON_DOCKER_URL' => '127.0.0.1',
        'BACKEND_PYTHON_DOCKER_PORT' => $backendPort,
        'DOCKER_SSL_INTERNAL_DIR' => '/tmp',
        'INTERNAL_PROXY_SECRET' => 'test-secret',
    ]);

    try {
        $base = "http://127.0.0.1:{$server['port']}";

        $getRes = httpRequest($base . '/api.php?path=/etudiants');
        assertSame(401, $getRes['status'], 'Expected 401 for unauthenticated GET /api.php');
        assertSame('{"error":"Unauthorized"}', $getRes['body']);

        $postRes = httpRequest(
            $base . '/api.php?path=/etudiants',
            'POST',
            ['Content-Type: application/json'],
            '{"test":true}'
        );
        assertSame(401, $postRes['status'], 'Expected 401 for unauthenticated POST /api.php');
        assertSame('{"error":"Unauthorized"}', $postRes['body']);

        $accepted = @stream_socket_accept($backendSocket, 0.05);
        assertFalse($accepted !== false, 'No HTTP connection should reach the backend API');
        if (is_resource($accepted)) {
            fclose($accepted);
        }
    } finally {
        proc_terminate($server['proc']);
        proc_close($server['proc']);
        fclose($backendSocket);
    }
});

registerTest('api.php rejects unsupported HTTP methods and invalid paths', function (): void {
    $webDir = dirname(__DIR__, 2);
    $server = startPhpServer($webDir, null, [
        'ENV' => 'dev',
        'GLITCHTIP_DSN' => '',
    ]);
    try {
        $base = "http://127.0.0.1:{$server['port']}";

        $methodRes = httpRequest($base . '/api.php?path=/etudiants', 'OPTIONS');
        assertSame(405, $methodRes['status']);

        $pathRes = httpRequest($base . '/api.php?path=../etc/passwd');
        assertSame(400, $pathRes['status']);
    } finally {
        proc_terminate($server['proc']);
        proc_close($server['proc']);
    }
});

registerTest('apiProxy ipInCidr and getClientIp handle trusted proxies safely', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/apiProxy.php';
        $out = [
            'exact' => ipInCidr('10.0.0.5', '10.0.0.5'),
            'v4_in' => ipInCidr('172.20.1.9', '172.20.0.0/16'),
            'v4_out' => ipInCidr('192.168.1.1', '172.20.0.0/16'),
            'v6_in' => ipInCidr('2001:db8::1', '2001:db8::/32'),
        ];
        putenv('TRUSTED_PROXY_IPS=172.20.0.0/16');
        $_SERVER['REMOTE_ADDR'] = '172.20.0.2';
        $_SERVER['HTTP_X_FORWARDED_FOR'] = '1.2.3.4, 203.0.113.42';
        $out['trusted_ip'] = getClientIp();
        $_SERVER['REMOTE_ADDR'] = '198.51.100.8';
        $out['untrusted_ip'] = getClientIp();
        echo json_encode($out);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertTrue($data['exact']);
    assertTrue($data['v4_in']);
    assertFalse($data['v4_out']);
    assertTrue($data['v6_in']);
    assertSame('203.0.113.42', $data['trusted_ip']);
    assertSame('198.51.100.8', $data['untrusted_ip']);
});
