// Règle ESLint : tout ce qui entre dans du HTML écrit en JavaScript est échappé
// (learnagement#T-105). Sont vérifiés les gabarits et concaténations qui contiennent une balise, et
// ce qu'on donne à innerHTML, outerHTML, insertAdjacentHTML, bindPopup et bindTooltip.
import { createSafety, HTML_PATTERN } from './safe-html.js';

const HTML_PROPERTIES = new Set(['innerHTML', 'outerHTML']);
const HTML_METHODS = { insertAdjacentHTML: 1, bindPopup: 0, bindTooltip: 0 };
const HANDLER_PATTERN = /\son[a-z]+\s*=\s*("[^"]*|'[^']*)$/i;
const URL_START_PATTERN = /\s(href|src|action|formaction)\s*=\s*["']?$/i;

function isHtmlText(node) {
    if (node.type === 'TemplateLiteral') return node.quasis.some((q) => HTML_PATTERN.test(q.value.raw));
    return node.type === 'Literal' && typeof node.value === 'string' && HTML_PATTERN.test(node.value);
}

/** Les morceaux d'une suite de `+`. */
function operands(node) {
    if (node.type !== 'BinaryExpression' || node.operator !== '+') return [node];
    return [...operands(node.left), ...operands(node.right)];
}

/** `escapeHtml(f(…))` : la fonction f appliquée avant l'échappement. */
function isEscapedCall(node, isWanted) {
    if (node.type !== 'CallExpression' || node.callee.name !== 'escapeHtml') return false;
    const [inner] = node.arguments;
    return inner?.type === 'CallExpression' && isWanted(inner.callee);
}

/**
 * Ce que l'échappement HTML ne suffit pas à couvrir : le JavaScript d'un attribut on… et le début
 * d'une adresse (`javascript:`). Rend le message à afficher, ou null.
 */
function contextProblem(prefix, node, isNumeric) {
    if (HANDLER_PATTERN.test(prefix)) {
        const isString = isEscapedCall(node, (callee) => callee.object?.name === 'JSON');
        return isString || isNumeric(node) ? null : 'handler';
    }
    if (URL_START_PATTERN.test(prefix) && node.type !== 'Literal') {
        return isEscapedCall(node, (callee) => callee.name === 'safeWebUrl') ? null : 'url';
    }
    return null;
}

export default {
    meta: {
        type: 'problem',
        schema: [],
        messages: {
            unescaped:
                'Valeur non échappée dans du HTML : escapeHtml() (ou textContent ; rawHtml() si c’est du HTML voulu).',
            handler: 'Dans un attribut on…, un nombre (Number(id)) ou escapeHtml(JSON.stringify(texte)).',
            url: 'En tête d’une adresse : escapeHtml(safeWebUrl(adresse)).',
        },
    },
    create(context) {
        const { isSafe, isNumeric } = createSafety(context.sourceCode);
        const reported = new Set();
        const report = (node, messageId) => {
            if (!reported.has(node)) {
                reported.add(node);
                context.report({ node, messageId });
            }
        };
        const check = (node) => isSafe(node) || report(node, 'unescaped');
        const checkTemplate = ({ quasis, expressions }) => {
            let prefix = '';
            expressions.forEach((node, index) => {
                prefix += quasis[index].value.raw;
                const problem = contextProblem(prefix, node, isNumeric);
                if (problem) report(node, problem);
                else check(node);
                prefix += '0';
            });
        };
        return {
            TemplateLiteral(node) {
                if (isHtmlText(node)) checkTemplate(node);
            },
            BinaryExpression(node) {
                const parts = operands(node);
                if (node.parent.operator !== '+' && parts.some(isHtmlText)) parts.forEach(check);
            },
            AssignmentExpression({ left, right }) {
                if (HTML_PROPERTIES.has(left.property?.name)) check(right);
            },
            CallExpression({ callee, arguments: args }) {
                const index = HTML_METHODS[callee.property?.name];
                if (index !== undefined && args[index]) check(args[index]);
            },
        };
    },
};
