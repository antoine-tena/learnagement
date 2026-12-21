<?php

declare(strict_types=1);

namespace Learnagement\Web\PHPStan;

use PhpParser\Node;
use PhpParser\Node\Expr;
use PhpParser\Node\Name;
use PhpParser\Node\Stmt;
use PhpParser\NodeFinder;
use PHPStan\Analyser\Scope;
use PHPStan\Node\FileNode;
use PHPStan\Rules\Rule;
use PHPStan\Rules\RuleError;
use PHPStan\Rules\RuleErrorBuilder;

/**
 * Tout ce qu'une page affiche est échappé (learnagement#T-105) : `<?= … ?>`, echo, print, exit et
 * printf. Les tests, qui écrivent dans un terminal, ne sont pas concernés.
 *
 * @implements Rule<FileNode>
 */
final class EscapedOutputRule implements Rule
{
    public function getNodeType(): string
    {
        return FileNode::class;
    }

    /** @return list<RuleError> */
    public function processNode(Node $node, Scope $scope): array
    {
        if (str_contains($scope->getFile(), '/tests/')) {
            return [];
        }
        $context = new HtmlContext();
        $errors = [];
        // L'ordre du parcours est celui du fichier : le HTML déjà lu dit où tombe l'affichage.
        $found = (new NodeFinder())->find(
            $node->getNodes(),
            fn (Node $child) => $child instanceof Stmt\InlineHTML || $this->outputs($child) !== []
        );
        foreach ($found as $child) {
            if ($child instanceof Stmt\InlineHTML) {
                $context->feed($child->value);
                continue;
            }
            array_push($errors, ...$this->errorsFor($child, $context));
        }
        return $errors;
    }

    /** @return list<RuleError> */
    private function errorsFor(Node $output, HtmlContext $context): array
    {
        $errors = [];
        foreach ($this->outputs($output) as $expr) {
            $refusal = $context->refusal($expr);
            if ($refusal !== null) {
                $errors[] = RuleErrorBuilder::message($refusal)
                    ->identifier('learnagement.unescapedOutput')
                    ->line($output->getStartLine())
                    ->build();
            }
        }
        return $errors;
    }

    /** @return array<int, Expr> ce que ce nœud écrit dans la réponse */
    private function outputs(Node $node): array
    {
        if ($node instanceof Stmt\Echo_) {
            return $node->exprs;
        }
        if ($node instanceof Expr\Print_ || ($node instanceof Expr\Exit_ && $node->expr !== null)) {
            return [$node->expr];
        }
        if ($node instanceof Expr\FuncCall && $node->name instanceof Name
            && in_array($node->name->toLowerString(), ['printf', 'vprintf'], true)) {
            return array_column($node->getArgs(), 'value');
        }
        return [];
    }
}
