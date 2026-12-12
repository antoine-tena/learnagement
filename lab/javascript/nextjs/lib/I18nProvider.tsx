"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useSyncExternalStore,
} from "react";
import {
  buildLocaleCookie,
  DEFAULT_LOCALE,
  Locale,
  readLocaleFromCookieString,
  resolveLocale,
  translate,
  TranslationParams,
} from "@/lib/i18n";

interface I18nContextValue {
  locale: Locale;
  setLocale: (nextLocale: Locale) => void;
  t: (key: string, params?: TranslationParams) => string;
}

const localeListeners = new Set<() => void>();

function subscribeLocale(listener: () => void): () => void {
  localeListeners.add(listener);
  return () => {
    localeListeners.delete(listener);
  };
}

function getClientLocaleSnapshot(): Locale {
  return readLocaleFromCookieString(document.cookie);
}

function getServerLocaleSnapshot(): Locale {
  return DEFAULT_LOCALE;
}

const I18nContext = createContext<I18nContextValue>({
  locale: DEFAULT_LOCALE,
  setLocale: () => {},
  t: (key: string, params?: TranslationParams) => translate(DEFAULT_LOCALE, key, params),
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const locale = useSyncExternalStore(
    subscribeLocale,
    getClientLocaleSnapshot,
    getServerLocaleSnapshot
  );

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const setLocale = useCallback((nextLocale: Locale) => {
    const validated = resolveLocale(nextLocale);
    document.cookie = buildLocaleCookie(validated);
    document.documentElement.lang = validated;
    localeListeners.forEach((listener) => listener());
  }, []);

  const t = useCallback(
    (key: string, params?: TranslationParams) => translate(locale, key, params),
    [locale]
  );

  const contextValue = useMemo(
    () => ({ locale, setLocale, t }),
    [locale, setLocale, t]
  );

  return <I18nContext.Provider value={contextValue}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  return useContext(I18nContext);
}
