// Ce qu'on peut glisser dans du HTML écrit en JavaScript sans le relire : du texte du code, un
// nombre, ou le résultat d'un échappement. Le reste est refusé (voir escaped-html.js).

export const HTML_PATTERN = /<\/?[a-z!]/i;

const NUMBER_FUNCTIONS = ['Number', 'parseInt', 'parseFloat'];
// rawHtml() est la décision écrite de l'appelant ; les autres échappent ou rendent un nombre.
const SAFE_FUNCTIONS = new Set([
    'escapeHtml',
    'rawHtml',
    'getLanguageFlags',
    'buildFiliereOptionsHtml',
    'buildSemestreOptionsHtml',
    ...NUMBER_FUNCTIONS,
]);
const CONSTANT_PATTERN = /^[A-Z][A-Z0-9_]*$/;
const NUMBER_METHODS = new Set(['toFixed', 'indexOf']);
const NUMBER_OBJECTS = new Set(['Math', 'Date']);

export function findVariable(scope, name) {
    for (let current = scope; current; current = current.upper) {
        const variable = current.set.get(name);
        if (variable) return variable;
    }
    return null;
}

/** Les valeurs qu'une fonction rend, sans entrer dans les fonctions qu'elle contient. */
function returnedValues(fn, visitorKeys) {
    if (fn.body.type !== 'BlockStatement') return [fn.body];
    const values = [];
    const walk = (node) => {
        if (!node || typeof node.type !== 'string' || /Function/.test(node.type)) return;
        if (node.type === 'ReturnStatement' && node.argument) values.push(node.argument);
        for (const key of visitorKeys[node.type] ?? []) [node[key]].flat().forEach(walk);
    };
    walk(fn.body);
    return values;
}

function functionOf(definition) {
    if (definition?.type === 'FunctionName') return definition.node;
    const init = definition?.type === 'Variable' ? definition.node.init : null;
    return /Function/.test(init?.type ?? '') ? init : null;
}

export function createSafety(sourceCode) {
    // Une variable ou une fonction en cours d'examen est tenue pour sûre (`html += …`, récursion).
    const pending = new Set();

    function guarded(key, check) {
        if (pending.has(key)) return true;
        pending.add(key);
        const isSafeValue = check();
        pending.delete(key);
        return isSafeValue;
    }

    function isSafeFunctionResult(fn) {
        return guarded(fn, () => returnedValues(fn, sourceCode.visitorKeys).every(isSafe));
    }

    function localFunction(identifier) {
        const variable = findVariable(sourceCode.getScope(identifier), identifier.name);
        return functionOf(variable?.defs[0]);
    }

    /** Sûre si toutes les valeurs qu'on lui donne le sont ; un paramètre ou un import ne l'est pas. */
    function isSafeVariable(identifier) {
        if (CONSTANT_PATTERN.test(identifier.name) || identifier.name === 'undefined') return true;
        const variable = findVariable(sourceCode.getScope(identifier), identifier.name);
        const definition = variable?.defs[0];
        if (definition?.type !== 'Variable' || definition.node.id.type !== 'Identifier') return false;
        return guarded(variable, () =>
            variable.references.filter((ref) => ref.isWrite()).every((ref) => ref.writeExpr && isSafe(ref.writeExpr)),
        );
    }

    function isSafeMapJoin(call) {
        const mapped = call.callee.object;
        if (mapped.type !== 'CallExpression' || mapped.callee.property?.name !== 'map') return false;
        const [callback] = mapped.arguments;
        const fn = callback?.type === 'Identifier' ? localFunction(callback) : callback;
        return Boolean(fn?.body) && isSafeFunctionResult(fn) && call.arguments.every(isSafe);
    }

    function isSafeCall({ callee, arguments: args }, call) {
        if (callee.type === 'MemberExpression') {
            const method = callee.property.name;
            if (method === 'join') return isSafeMapJoin(call);
            return NUMBER_METHODS.has(method) || NUMBER_OBJECTS.has(callee.object.name);
        }
        if (callee.type !== 'Identifier') return false;
        // Les paramètres de tr() entrent tels quels dans la traduction, comme ceux de String().
        if (callee.name === 'tr' || callee.name === 'String') return args.every(isSafe);
        if (SAFE_FUNCTIONS.has(callee.name)) return true;
        const fn = localFunction(callee);
        return fn !== null && isSafeFunctionResult(fn);
    }

    function isSafe(node) {
        switch (node.type) {
            case 'Literal':
            case 'UnaryExpression':
            case 'UpdateExpression':
                return true;
            case 'TemplateLiteral':
                // Un gabarit qui contient du HTML est vérifié à sa propre place.
                return node.quasis.some((q) => HTML_PATTERN.test(q.value.raw)) || node.expressions.every(isSafe);
            case 'ConditionalExpression':
                return isSafe(node.consequent) && isSafe(node.alternate);
            case 'LogicalExpression':
                return (node.operator === '&&' || isSafe(node.left)) && isSafe(node.right);
            case 'BinaryExpression':
                return node.operator !== '+' || (isSafe(node.left) && isSafe(node.right));
            case 'ObjectExpression':
                return node.properties.every((property) => property.value && isSafe(property.value));
            case 'MemberExpression':
                return node.property.name === 'length';
            case 'Identifier':
                return isSafeVariable(node);
            case 'CallExpression':
                return isSafeCall(node, node);
            default:
                return false;
        }
    }

    /** Un nombre ne peut pas sortir d'une chaîne JavaScript : seul admis dans un attribut on…. */
    function isNumeric(node) {
        switch (node.type) {
            case 'Literal':
            case 'UpdateExpression':
                return true;
            case 'ConditionalExpression':
                return isNumeric(node.consequent) && isNumeric(node.alternate);
            case 'Identifier':
                return isNumericVariable(node);
            case 'CallExpression':
                if (node.callee.name === 'String') return node.arguments.every(isNumeric);
                return NUMBER_FUNCTIONS.includes(node.callee.name) || NUMBER_METHODS.has(node.callee.property?.name);
            default:
                return false;
        }
    }

    function isNumericVariable(identifier) {
        const variable = findVariable(sourceCode.getScope(identifier), identifier.name);
        if (variable?.defs[0]?.type !== 'Variable') return false;
        const writes = variable.references.filter((ref) => ref.isWrite());
        return writes.every((ref) => ref.writeExpr && isNumeric(ref.writeExpr));
    }

    return { isSafe, isNumeric };
}
