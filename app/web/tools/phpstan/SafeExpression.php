<?php

declare(strict_types=1);

namespace Learnagement\Web\PHPStan;

use PhpParser\Node\Arg;
use PhpParser\Node\Expr;
use PhpParser\Node\Identifier;
use PhpParser\Node\Name;
use PhpParser\Node\Scalar;

/** Ce qu'une page peut afficher sans risque : du texte du code, un nombre, ou un échappement. */
final class SafeExpression
{
    private const SAFE_FUNCTIONS = [
        'htmlspecialchars', 'raw_html', 'json_body', 'relayed_body',
        'count', 'array_sum', 'round', 'intval', 'date', 'urlencode', 'rawurlencode',
    ];

    /** Les méthodes de `$t` : elles échappent, ou rendent un gabarit vérifié à son tour. */
    private const TEMPLATE_METHODS = [
        'e', 'js', 'mailto', 'component', 'slot', 'asset', 'script', 'stylesheet', 'partial', 'render',
    ];

    public static function isSafe(Expr $expr): bool
    {
        return match (true) {
            $expr instanceof Scalar\InterpolatedString => self::areSafe($expr->parts),
            $expr instanceof Scalar, $expr instanceof Expr\ConstFetch,
            $expr instanceof Expr\ClassConstFetch => true,
            $expr instanceof Expr\Cast\Int_, $expr instanceof Expr\Cast\Double,
            $expr instanceof Expr\Cast\Bool_ => true,
            $expr instanceof Expr\BinaryOp\Concat,
            $expr instanceof Expr\BinaryOp\Coalesce => self::areSafe([$expr->left, $expr->right]),
            // Le reste des opérateurs donne un nombre ou un booléen, sauf `|>`.
            $expr instanceof Expr\BinaryOp => $expr->getOperatorSigil() !== '|>',
            $expr instanceof Expr\Ternary => self::areSafe([$expr->if ?? $expr->cond, $expr->else]),
            $expr instanceof Expr\Match_ => self::areSafe(array_column($expr->arms, 'body')),
            $expr instanceof Expr\FuncCall => self::isSafeFunction($expr),
            $expr instanceof Expr\MethodCall => self::isSafeMethod($expr),
            default => false,
        };
    }

    /** @param array<mixed> $parts */
    private static function areSafe(array $parts): bool
    {
        foreach ($parts as $part) {
            if ($part instanceof Expr && !self::isSafe($part)) {
                return false;
            }
        }
        return true;
    }

    private static function isSafeFunction(Expr\FuncCall $call): bool
    {
        if (!$call->name instanceof Name) {
            return false;
        }
        $function = $call->name->toLowerString();
        if ($function === 'htmlspecialchars') {
            return self::keepsBothQuotes($call->getArgs());
        }
        return in_array($function, self::SAFE_FUNCTIONS, true);
    }

    /** @param array<int, Arg> $args */
    private static function keepsBothQuotes(array $args): bool
    {
        if (!isset($args[1])) {
            return true;
        }
        $flags = $args[1]->value;
        while ($flags instanceof Expr\BinaryOp\BitwiseOr) {
            if (self::isQuoteFlag($flags->right)) {
                return true;
            }
            $flags = $flags->left;
        }
        return self::isQuoteFlag($flags);
    }

    private static function isQuoteFlag(Expr $flag): bool
    {
        return $flag instanceof Expr\ConstFetch && $flag->name->toString() === 'ENT_QUOTES';
    }

    private static function isSafeMethod(Expr\MethodCall $call): bool
    {
        if (!$call->name instanceof Identifier) {
            return false;
        }
        $method = $call->name->toString();
        if ($call->var instanceof Expr\Variable && $call->var->name === 't') {
            return in_array($method, self::TEMPLATE_METHODS, true);
        }
        // $date->format('d/m/Y') : le format est écrit dans le code.
        $args = $call->getArgs();
        return $method === 'format' && isset($args[0]) && $args[0]->value instanceof Scalar\String_;
    }
}
