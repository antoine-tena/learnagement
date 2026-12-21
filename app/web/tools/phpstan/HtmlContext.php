<?php

declare(strict_types=1);

namespace Learnagement\Web\PHPStan;

use PhpParser\Node\Expr;
use PhpParser\Node\Identifier;
use PhpParser\Node\Name;
use PhpParser\Node\Scalar;

/** Où tombe un affichage dans la page : un échappement HTML ne protège pas du JavaScript. */
final class HtmlContext
{
    private const HANDLER_PATTERN = '/\son[a-z]+\s*=\s*("[^"]*|\'[^\']*)$/i';

    private string $html = '';

    public function feed(string $chunk): void
    {
        $this->html .= $chunk;
    }

    /** Pourquoi cet affichage est refusé ici, ou null. */
    public function refusal(Expr $expr): ?string
    {
        // raw_html() est la décision écrite de l'appelant : acceptée partout.
        if ($this->isRawHtml($expr)) {
            return null;
        }
        if (!SafeExpression::isSafe($expr)) {
            return 'Affichage non échappé : $t->e() en HTML, $t->js() en JavaScript, '
                . 'raw_html() pour du HTML construit par l\'application.';
        }
        if ($this->isInScript() && !$this->isScriptValue($expr)) {
            return 'Dans <script>, une valeur s\'écrit avec $t->js().';
        }
        if (preg_match(self::HANDLER_PATTERN, $this->html) === 1 && !$this->isHandlerValue($expr)) {
            return 'Dans un attribut on…, une valeur s\'écrit $t->e($t->js(…)).';
        }
        return null;
    }

    private function isRawHtml(Expr $expr): bool
    {
        return $expr instanceof Expr\FuncCall && $expr->name instanceof Name
            && $expr->name->toLowerString() === 'raw_html';
    }

    private function isInScript(): bool
    {
        $opening = strripos($this->html, '<script');
        if ($opening === false) {
            return false;
        }
        $closing = strripos($this->html, '</script');
        // Entre `<script` et son `>`, on est encore dans les attributs de la balise.
        return ($closing === false || $closing < $opening) && strpos($this->html, '>', $opening) !== false;
    }

    private function isScriptValue(Expr $expr): bool
    {
        if ($expr instanceof Expr\Ternary) {
            return $this->isScriptValue($expr->if ?? $expr->cond) && $this->isScriptValue($expr->else);
        }
        return $expr instanceof Scalar || $this->isTemplateCall($expr, ['js', 'script']);
    }

    private function isHandlerValue(Expr $expr): bool
    {
        if ($expr instanceof Scalar) {
            return true;
        }
        if (!$this->isTemplateCall($expr, ['e'])) {
            return false;
        }
        $args = $expr instanceof Expr\MethodCall ? $expr->getArgs() : [];
        return isset($args[0]) && $this->isTemplateCall($args[0]->value, ['js']);
    }

    /** @param array<int, string> $methods */
    private function isTemplateCall(Expr $expr, array $methods): bool
    {
        return $expr instanceof Expr\MethodCall
            && $expr->var instanceof Expr\Variable && $expr->var->name === 't'
            && $expr->name instanceof Identifier && in_array($expr->name->toString(), $methods, true);
    }
}
