import frMessages from "@/locales/fr.json";
import enMessages from "@/locales/en.json";

export const SUPPORTED_LOCALES = ["fr", "en"] as const;
export type Locale = (typeof SUPPORTED_LOCALES)[number];

export const DEFAULT_LOCALE: Locale = "fr";
export const LOCALE_COOKIE_NAME = "lnm_lang";
export const LOCALE_COOKIE_MAX_AGE_SECONDS = 31536000;

type MessageTree = { [key: string]: string | MessageTree };
export type TranslationParams = Record<string, string | number>;

const CATALOGS: Record<Locale, MessageTree> = {
  fr: frMessages,
  en: enMessages,
};

export function isValidLocale(value: unknown): value is Locale {
  return typeof value === "string" && (SUPPORTED_LOCALES as readonly string[]).includes(value);
}

export function normalizeLocale(candidate: string | null | undefined): Locale | null {
  if (!candidate) {
    return null;
  }
  const primaryTag = candidate.trim().toLowerCase().split(/[-_]/)[0] ?? "";
  return isValidLocale(primaryTag) ? primaryTag : null;
}

export function resolveLocale(candidate: string | null | undefined): Locale {
  return normalizeLocale(candidate) ?? DEFAULT_LOCALE;
}

export function readLocaleFromCookieString(cookieHeader: string | null | undefined): Locale {
  if (!cookieHeader) {
    return DEFAULT_LOCALE;
  }
  for (const part of cookieHeader.split(";")) {
    const [rawName, ...rawValueParts] = part.trim().split("=");
    if (rawName === LOCALE_COOKIE_NAME) {
      return resolveLocale(decodeURIComponent(rawValueParts.join("=")));
    }
  }
  return DEFAULT_LOCALE;
}

export function buildLocaleCookie(locale: Locale): string {
  const validated = resolveLocale(locale);
  return `${LOCALE_COOKIE_NAME}=${validated}; path=/; max-age=${LOCALE_COOKIE_MAX_AGE_SECONDS}; samesite=lax`;
}

function lookupKey(catalog: MessageTree, key: string): string | null {
  let current: string | MessageTree | undefined = catalog;
  for (const segment of key.split(".")) {
    if (typeof current !== "object" || current === null || !(segment in current)) {
      return null;
    }
    current = current[segment];
  }
  return typeof current === "string" ? current : null;
}

function interpolate(template: string, params?: TranslationParams): string {
  if (!params) {
    return template;
  }
  return template.replace(/\{(\w+)\}/g, (match, name: string) =>
    Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : match
  );
}

export function translate(locale: Locale, key: string, params?: TranslationParams): string {
  const targetLocale = resolveLocale(locale);
  const localized = lookupKey(CATALOGS[targetLocale], key);
  const fallback =
    localized === null && targetLocale !== DEFAULT_LOCALE
      ? lookupKey(CATALOGS[DEFAULT_LOCALE], key)
      : null;

  return interpolate(localized ?? fallback ?? key, params);
}
