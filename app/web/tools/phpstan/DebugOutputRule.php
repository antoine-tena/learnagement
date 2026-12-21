<?php

declare(strict_types=1);

namespace Learnagement\Web\PHPStan;

use PhpParser\Node;
use PhpParser\Node\Expr\FuncCall;
use PhpParser\Node\Name;
use PhpParser\Node\Stmt\InlineHTML;
use PHPStan\Analyser\Scope;
use PHPStan\Rules\Rule;
use PHPStan\Rules\RuleError;
use PHPStan\Rules\RuleErrorBuilder;

/**
 * Aucun affichage de débogage dans une page (learnagement#T-100), et pas de HTML construit par un
 * script écrit dans la page : il va dans scripts/, où ESLint vérifie qu'il est échappé.
 *
 * @implements Rule<Node>
 */
final class DebugOutputRule implements Rule
{
    private const DEBUG_FUNCTIONS = ['var_dump', 'print_r', 'var_export', 'dd'];

    private const INLINE_PATTERNS = [
        '/console\.(log|debug|info|table|trace|dir)\b/' => 'console.log() dans une page : le retirer.',
        '/innerHTML|outerHTML|insertAdjacentHTML|document\.write/' =>
            'HTML construit par un script de page : le mettre dans scripts/, qu\'ESLint vérifie.',
    ];

    public function getNodeType(): string
    {
        return Node::class;
    }

    /** @return list<RuleError> */
    public function processNode(Node $node, Scope $scope): array
    {
        if (str_contains($scope->getFile(), '/tests/')) {
            return [];
        }
        $errors = [];
        foreach ($this->findings($node) as [$message, $line]) {
            $errors[] = RuleErrorBuilder::message($message)
                ->identifier('learnagement.debugOutput')
                ->line($line)
                ->build();
        }
        return $errors;
    }

    /** @return list<array{0: string, 1: int}> chaque défaut et sa ligne */
    private function findings(Node $node): array
    {
        if ($node instanceof FuncCall && $node->name instanceof Name
            && in_array($node->name->toLowerString(), self::DEBUG_FUNCTIONS, true)) {
            $message = $node->name . '() : un affichage de débogage ne se livre pas, écrire dans getLogger().';
            return [[$message, $node->getStartLine()]];
        }
        return $node instanceof InlineHTML ? $this->inlineFindings($node) : [];
    }

    /** @return list<array{0: string, 1: int}> */
    private function inlineFindings(InlineHTML $node): array
    {
        $findings = [];
        foreach (self::INLINE_PATTERNS as $pattern => $message) {
            if (preg_match($pattern, $node->value, $match, PREG_OFFSET_CAPTURE) === 1) {
                // Un bloc de HTML couvre plusieurs lignes : celle du défaut, pas celle du bloc.
                $linesBefore = substr_count(substr($node->value, 0, $match[0][1]), "\n");
                $findings[] = [$message, $node->getStartLine() + $linesBefore];
            }
        }
        return $findings;
    }
}
