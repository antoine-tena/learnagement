"use client";

import React from "react";
import { SUPPORTED_LOCALES } from "@/lib/i18n";
import { useI18n } from "@/lib/I18nProvider";

export function LanguageSwitcher() {
  const { locale, setLocale, t } = useI18n();

  return (
    <div
      role="group"
      aria-label={t("nav.language")}
      className="inline-flex items-center rounded border border-gray-300 text-xs font-semibold overflow-hidden"
    >
      {SUPPORTED_LOCALES.map((code) => {
        const isActive = locale === code;
        return (
          <button
            key={code}
            type="button"
            onClick={() => setLocale(code)}
            aria-label={t(`nav.switch_to_${code}`)}
            aria-pressed={isActive}
            className={`px-2 py-1 transition-colors ${
              isActive
                ? "bg-usmb-dark-blue text-white"
                : "bg-white text-gray-700 hover:bg-gray-100"
            }`}
          >
            {code.toUpperCase()}
          </button>
        );
      })}
    </div>
  );
}
