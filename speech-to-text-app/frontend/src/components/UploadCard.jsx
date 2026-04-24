import { useState } from "react";
import { LANGUAGES, OUTPUT_LANGUAGE_OPTIONS } from "../constants/languages";

export default function UploadCard({ onUpload }) {
  const [file, setFile] = useState(null);
  const [language, setLanguage] = useState("en");
  const [targetLanguage, setTargetLanguage] = useState("source");
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please choose an audio file.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      await onUpload({
        file,
        language,
        targetLanguage,
        title: title || file.name,
        sync: false
      });
      setFile(null);
      setTitle("");
      setTargetLanguage("source");
      e.target.reset();
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Upload failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form
      onSubmit={submit}
      className="rounded-[2rem] border border-white/10 bg-slate-950/65 p-5 shadow-[0_30px_80px_rgba(15,23,42,0.35)] backdrop-blur sm:p-6"
    >
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-cyan-300">Batch Studio</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">Upload audio for transcript or conversion</h2>
          <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">
            Smaller files complete instantly. Larger files move to the processing queue automatically so the app stays smooth.
          </p>
        </div>
        <div className="rounded-2xl border border-cyan-400/20 bg-cyan-400/10 px-4 py-3 text-sm text-cyan-100">
          Output options include original transcript or English conversion.
        </div>
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-200">Transcript title</span>
          <input
            className="w-full rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-3 text-white outline-none transition focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20"
            placeholder="Client interview, class lecture, meeting notes..."
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </label>
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-200">Spoken language</span>
          <select
            className="w-full rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-3 text-white outline-none transition focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
          >
            {LANGUAGES.map((item) => (
              <option key={item.code} value={item.code}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-200">Output language</span>
          <select
            className="w-full rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-3 text-white outline-none transition focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20"
            value={targetLanguage}
            onChange={(e) => setTargetLanguage(e.target.value)}
          >
            {OUTPUT_LANGUAGE_OPTIONS.map((item) => (
              <option key={item.code} value={item.code}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-slate-200">Audio file</span>
          <input
            className="block w-full rounded-2xl border border-dashed border-white/20 bg-slate-900/60 p-4 text-sm text-slate-200 file:mr-4 file:rounded-xl file:border-0 file:bg-cyan-400 file:px-4 file:py-2 file:font-medium file:text-slate-950 hover:file:bg-cyan-300"
            type="file"
            accept=".wav,.mp3,.flac,.m4a,.webm"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
        </label>
      </div>

      <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm text-slate-400">
          Best results: clean speech, one speaker at a time, and <span className="text-slate-200">English conversion</span> when needed.
        </p>
        <button
          disabled={loading}
          className="rounded-2xl bg-amber-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-amber-200 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? "Processing..." : "Upload Audio"}
        </button>
      </div>

      {error && <p className="mt-4 text-sm text-rose-300">{error}</p>}
    </form>
  );
}
