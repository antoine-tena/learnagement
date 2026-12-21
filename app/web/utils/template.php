<?php

declare(strict_types=1);

require_once __DIR__ . '/output.php';

class Template
{
    private string $viewsPath;
    private string $componentsPath;
    private string $assetsPath;
    private string $scriptsPath;
    private array $globals = [];

    private string $baseUrl;
    private ?string $parentLayout = null;
    private array $slots = [];
    private ?string $currentSlot = null;

    public ?Router $router;

    public function __construct(
        string $viewsPath,
        ?Router $router = null,
        string $componentsPath = '',
        string $scriptsPath = '',
        string $assetsPath = '',
        string $baseUrl = ''
        ) {
            $this->router = $router;
            $this->viewsPath = rtrim($viewsPath, '/');
            $this->assetsPath = rtrim($assetsPath, '/');
            $this->baseUrl = rtrim($baseUrl, '/');
            $this->componentsPath = $componentsPath
                ? rtrim($componentsPath, '/')
                : $this->viewsPath . '/components';
            $this->scriptsPath = $scriptsPath
                ? rtrim($scriptsPath, '/')
                : $this->viewsPath . '/scripts';
        }
    public function share(string $key, mixed $value): void
    {
        $this->globals[$key] = $value;
    }

    public function render(string $view, array $data = []): string
    {
        $this->parentLayout = null;
        $this->slots = [];
        $this->currentSlot = null;

        $content = $this->renderFile($this->resolvePath($view), $data);

        // Remonte la chaîne de layouts jusqu'au sommet
        while ($this->parentLayout !== null) {
            $layout = $this->parentLayout;
            $this->parentLayout = null;
            $content = $this->renderFile($this->resolvePath($layout), $data);
        }

        return $content;
    }

    public function extend(string $layout): void
    {
        $this->parentLayout = $layout;
    }

    public function slot(string $name, string $default = ''): string
    {
        return $this->slots[$name] ?? $default;
    }

    public function startSlot(string $name): void
    {
        $this->currentSlot = $name;
        ob_start();
    }

    public function endSlot(): void
    {
        if ($this->currentSlot === null) {
            throw new RuntimeException('endSlot() appelé sans startSlot().');
        }
        $this->slots[$this->currentSlot] = ob_get_clean();
        $this->currentSlot = null;
    }

    public function component(string $name, array $props = []): string
    {
        $path = $this->componentsPath . '/' . str_replace('.', '/', $name) . '.php';
        if (!file_exists($path)) {
            throw new RuntimeException("Composant introuvable : {$path}");
        }
        $props['uuid'] = uniqid($name . '_');
        return $this->renderFile($path, $props);
    }

    public function asset(string $path): string
    {
        $path = $this->assetsPath . '/' . ltrim($path, '/');
        return $this->renderFile($path, []);
    }

    public function script(string $name, array $props = []): string {
        $path = $this->scriptsPath . '/' . str_replace('.', '/', $name) . '.js';
        if (!file_exists($path)) {
            throw new RuntimeException("Composant introuvable : {$path}");
        }
        return $this->renderFile($path, $props);
    }

    public function stylesheet(string $name): string {
        $path = $this->viewsPath . '/' . str_replace('.', '/', $name) . '.css';
        if (!file_exists($path)) {
            throw new RuntimeException("Feuille de style introuvable : {$path}");
        }
        return $this->renderFile($path, []);
    }

    public function url(string $path): string
    {
        return $this->baseUrl . '/' . ltrim($path, '/');
    }

    public function partial(string $view, array $data = []): string
    {
        return $this->renderFile($this->resolvePath($view), $data);
    }

    public function attrs(array $attrs): string
    {
        return implode(' ', array_map(
            fn($k, $v) => sprintf('%s="%s"', $k, htmlspecialchars($v, ENT_QUOTES)),
            array_keys($attrs),
            $attrs
        ));
    }

    public function e(mixed $value): string
    {
        return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }

    /** Une valeur écrite dans du JavaScript ; dans un attribut, passer le résultat par e(). */
    public function js(mixed $value): string
    {
        return json_encode(
            $value,
            JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT
            | JSON_INVALID_UTF8_SUBSTITUTE | JSON_THROW_ON_ERROR
        );
    }

    /** Le `href` d'un lien mailto:, échappé : l'adresse ne peut pas y ajouter d'en-tête. */
    public function mailto(string $mail): string
    {
        return $this->e('mailto:' . str_replace('%40', '@', rawurlencode($mail)));
    }

    // -------------------------------------------------------------------------
    // Internals
    // -------------------------------------------------------------------------

    private function resolvePath(string $view): string
    {
        $path = $this->viewsPath . '/' . str_replace('.', '/', $view);
        if (!str_ends_with($path, '.php')) {
            $path .= '.php';
        }
        return $path;
    }

    private function renderFile(string $__path, array $__data): string
    {
        if (!file_exists($__path)) {
            throw new RuntimeException("Template introuvable : {$__path}");
        }

        $t = $this;

        extract(array_merge($this->globals, $__data), EXTR_SKIP);

        ob_start();
        include $__path;
        return ob_get_clean();
    }
}
