<?php

declare(strict_types=1);

/** @return array{exit: int, stdout: string} PHPStan et les règles de l'application sur une page */
function analysePage(string $page): array
{
    $webDir = dirname(__DIR__, 2);
    $file = tempnam(sys_get_temp_dir(), 'lm_page_') . '.php';
    file_put_contents($file, $page);
    $command = [PHP_BINARY, "{$webDir}/vendor/bin/phpstan", 'analyse', '--no-progress',
        '--memory-limit=1G', '--error-format=raw', '-c', "{$webDir}/phpstan.neon.dist", $file];
    $proc = proc_open($command, [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, $webDir);
    $stdout = (string) stream_get_contents($pipes[1]) . (string) stream_get_contents($pipes[2]);
    $exit = proc_close($proc);
    unlink($file);
    return ['exit' => $exit, 'stdout' => $stdout];
}

registerTest('rules: an unescaped value is refused, in every way of writing it', function (): void {
    $refused = [
        '<p><?= $row["nom"] ?></p>',
        '<p><?php echo "Bonjour " . $name; ?></p>',
        '<p><?= $ok ? $t->e($name) : $name ?></p>',
        '<a href="<?= $t->router->href("home") ?>">x</a>',
        '<script>const name = <?= json_encode($name) ?>;</script>',
        '<script>const name = "<?= $t->e($name) ?>";</script>',
        '<button onclick="open(\'<?= htmlspecialchars($id) ?>\')">x</button>',
        '<p><?= htmlspecialchars($name, ENT_NOQUOTES) ?></p>',
        '<?php print $name; ?>',
        '<?php printf("%s", $name); ?>',
        '<?php exit($name); ?>',
    ];
    $result = analysePage(implode("\n", $refused) . "\n");
    assertSame(1, $result['exit'], $result['stdout']);
    foreach (array_keys($refused) as $index) {
        $line = $index + 1;
        assertTrue(
            preg_match("/\.php:{$line}:/", $result['stdout']) === 1,
            "ligne {$line} acceptée : {$refused[$index]}\n{$result['stdout']}"
        );
    }
});

registerTest('rules: escaped, literal and explicitly raw values are accepted', function (): void {
    $accepted = [
        '<p class="<?= $isActive ? "on" : "off" ?>"><?= $t->e($name) ?></p>',
        '<p><?= htmlspecialchars($name) ?> <?= count($rows) ?> <?= date("d/m/Y") ?></p>',
        '<script>const name = <?= $t->js($name) ?>;</script>',
        '<script src="/map.js?key=<?= urlencode($key) ?>"></script>',
        '<button onclick="open(<?= $t->e($t->js($id)) ?>)">x</button>',
        '<div><?= $t->component("footer") ?><?= raw_html($iconSvg) ?></div>',
    ];
    $result = analysePage(implode("\n", $accepted) . "\n");
    assertSame(0, $result['exit'], $result['stdout']);
});

registerTest('rules: debugging output is refused', function (): void {
    $refused = [
        '<?php var_dump($rows); ?>',
        '<?php print_r($rows); ?>',
        '<?php dd($rows); ?>',
        '<script>console.log("x");</script>',
        '<script>document.body.innerHTML = window.name;</script>',
    ];
    $result = analysePage(implode("\n", $refused) . "\n");
    assertSame(1, $result['exit'], $result['stdout']);
    foreach (array_keys($refused) as $index) {
        $line = $index + 1;
        assertTrue(preg_match("/\.php:{$line}:/", $result['stdout']) === 1, $refused[$index]);
    }
});
