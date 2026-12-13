import { useSyncExternalStore } from "react";

/** Language for the drafts a student copies or sends (complaint, reply, WhatsApp warning).
 *  Until the student picks one, it follows the offer: a Hindi offer gets Hindi drafts. */
export type Lang = "en" | "hi";

const KEY = "scamshield.lang";
let chosen: Lang | null = null;
let loaded = false;
const subs = new Set<() => void>();

function read(): Lang | null {
  if (!loaded && typeof window !== "undefined") {
    loaded = true;
    const v = window.localStorage.getItem(KEY);
    chosen = v === "en" || v === "hi" ? v : null;
  }
  return chosen;
}

export function setDraftLang(lang: Lang) {
  chosen = lang;
  loaded = true;
  try {
    window.localStorage.setItem(KEY, lang);
  } catch {
    /* private mode: the choice just lasts for this visit */
  }
  subs.forEach((f) => f());
}

function subscribe(f: () => void) {
  subs.add(f);
  return () => {
    subs.delete(f);
  };
}

export function useDraftLang(offerLang: Lang = "en"): Lang {
  return useSyncExternalStore(subscribe, read, () => null) ?? offerLang;
}
