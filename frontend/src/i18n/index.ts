import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import da from "./da.json";
import en from "./en.json";

const STORAGE_KEY = "planning.language";

function storedLanguage(): string {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? "da";
  } catch {
    return "da";
  }
}

void i18n.use(initReactI18next).init({
  resources: { da: { translation: da }, en: { translation: en } },
  lng: storedLanguage(),
  fallbackLng: "da",
  interpolation: { escapeValue: false },
});

i18n.on("languageChanged", (lng) => {
  document.documentElement.lang = lng;
  try {
    localStorage.setItem(STORAGE_KEY, lng);
  } catch {
    /* private mode: language is not remembered */
  }
});

export default i18n;
