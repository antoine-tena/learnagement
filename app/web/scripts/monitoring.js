const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;
const BEARER_RE = /\bBearer\s+[A-Za-z0-9\-._~+/]+=*/gi;
const SENSITIVE_KEYS = new Set([
    'authorization',
    'cookie',
    'cookies',
    'email',
    'jwt',
    'login',
    'mail',
    'password',
    'passwd',
    'secret',
    'session',
    'set-cookie',
    'token',
    'access_token',
    'refresh_token',
    'username',
    'x-api-key',
    'x-internal-token',
]);

export function scrubString(value) {
    return value.replace(EMAIL_RE, '[email]').replace(BEARER_RE, 'Bearer [filtered]');
}

export function scrubValue(value, key = null) {
    if (key !== null && SENSITIVE_KEYS.has(key.toLowerCase())) {
        return '[filtered]';
    }
    if (typeof value === 'string') {
        return scrubString(value);
    }
    if (Array.isArray(value)) {
        return value.map((item) => scrubValue(item));
    }
    if (value !== null && typeof value === 'object') {
        const cleaned = {};
        for (const [k, v] of Object.entries(value)) {
            cleaned[k] = scrubValue(v, k);
        }
        return cleaned;
    }
    return value;
}

export function scrubEvent(event) {
    const cleaned = { ...event };
    if (cleaned.request && typeof cleaned.request === 'object') {
        const req = { ...cleaned.request };
        delete req.data;
        delete req.cookies;
        delete req.query_string;
        if (typeof req.url === 'string') {
            req.url = scrubString(req.url.split('?')[0]);
        }
        if (req.headers && typeof req.headers === 'object') {
            req.headers = scrubValue(req.headers);
        }
        cleaned.request = req;
    }
    if (cleaned.user && typeof cleaned.user === 'object') {
        if (cleaned.user.id !== undefined && cleaned.user.id !== null) {
            cleaned.user = { id: cleaned.user.id };
        } else {
            delete cleaned.user;
        }
    }
    for (const field of ['message', 'exception', 'extra', 'contexts', 'tags']) {
        if (cleaned[field] !== undefined) {
            cleaned[field] = scrubValue(cleaned[field]);
        }
    }
    return cleaned;
}

export function parseDsn(dsn) {
    if (typeof dsn !== 'string' || dsn.trim() === '') {
        return null;
    }
    try {
        const url = new URL(dsn.trim());
        // Le dernier segment est le projet ; ce qui le précède, le chemin où GlitchTip est servi
        const segments = url.pathname.split('/').filter(Boolean);
        const projectId = segments.pop();
        if (!url.username || !projectId) {
            return null;
        }
        const prefix = segments.map((segment) => `/${segment}`).join('');
        return {
            endpoint: `${url.protocol}//${url.host}${prefix}/api/${projectId}/store/`,
            publicKey: url.username,
        };
    } catch {
        return null;
    }
}

export function initMonitoring(config, win = typeof window !== 'undefined' ? window : null) {
    const parsed = parseDsn(config?.dsn);
    if (!parsed || !win) {
        return false;
    }
    const send = (type, value) => {
        const event = scrubEvent({
            timestamp: new Date().toISOString(),
            platform: 'javascript',
            environment: config.environment || 'dev',
            level: 'error',
            exception: { values: [{ type, value: String(value || 'Error') }] },
            request: { url: win.location?.pathname || '/' },
            user: config.userId !== undefined && config.userId !== null ? { id: config.userId } : undefined,
        });
        if (typeof win.fetch === 'function') {
            win.fetch(parsed.endpoint, {
                method: 'POST',
                keepalive: true,
                headers: {
                    'Content-Type': 'application/json',
                    'X-Sentry-Auth': `Sentry sentry_version=7, sentry_key=${parsed.publicKey}`,
                },
                body: JSON.stringify(event),
            }).catch(() => {});
        }
    };
    win.addEventListener('error', (err) => {
        send(err?.error?.name || 'Error', err?.message || 'Script error');
    });
    win.addEventListener('unhandledrejection', (err) => {
        const reason = err?.reason;
        send(reason?.name || 'UnhandledRejection', reason?.message || String(reason));
    });
    return true;
}

if (typeof window !== 'undefined' && window.__LEARNAGEMENT_MONITORING__) {
    initMonitoring(window.__LEARNAGEMENT_MONITORING__, window);
}
