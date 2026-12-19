import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import ar from "@/i18n/locales/ar.json";
import en from "@/i18n/locales/en.json";
import fr from "@/i18n/locales/fr.json";

export const LOCALES = [
  { code: "en", label: "English", native: "English", dir: "ltr" },
  { code: "fr", label: "French", native: "Français", dir: "ltr" },
  { code: "ar", label: "Arabic", native: "العربية", dir: "rtl" },
];

export const DEFAULT_LOCALE = "en";
export const LOCALE_STORAGE_KEY = "erp_locale";

export function getStoredLocale() {
  try {
    const stored = localStorage.getItem(LOCALE_STORAGE_KEY);
    if (LOCALES.some((l) => l.code === stored)) return stored;
  } catch {
    /* ignore */
  }
  return DEFAULT_LOCALE;
}

export function getLocaleMeta(code) {
  return LOCALES.find((l) => l.code === code) || LOCALES[0];
}

/** Apply html lang/dir for the active locale (needed for Arabic RTL). */
export function applyDocumentLocale(code) {
  const meta = getLocaleMeta(code);
  const root = document.documentElement;
  root.lang = meta.code;
  root.dir = meta.dir;
}

const initial = getStoredLocale();
applyDocumentLocale(initial);

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    fr: { translation: fr },
    ar: { translation: ar },
  },
  lng: initial,
  fallbackLng: DEFAULT_LOCALE,
  interpolation: { escapeValue: false },
  returnNull: false,
});

i18n.on("languageChanged", (lng) => {
  applyDocumentLocale(lng);
  try {
    localStorage.setItem(LOCALE_STORAGE_KEY, lng);
  } catch {
    /* ignore */
  }
});

export default i18n;
