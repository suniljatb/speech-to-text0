export const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi" },
  { code: "es", label: "Spanish" },
  { code: "fr", label: "French" },
  { code: "de", label: "German" },
  { code: "ta", label: "Tamil" },
  { code: "bn", label: "Bengali" }
];

export const OUTPUT_LANGUAGE_OPTIONS = [
  { code: "source", label: "Same as source audio" },
  { code: "en", label: "Convert transcript to English" }
];

export const LANGUAGE_LABELS = Object.fromEntries(LANGUAGES.map(({ code, label }) => [code, label]));
