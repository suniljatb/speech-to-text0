import { LANGUAGE_LABELS } from "../constants/languages";

const STATUS_STYLES = {
  completed: "border-emerald-400/20 bg-emerald-500/10 text-emerald-100",
  queued: "border-amber-400/20 bg-amber-500/10 text-amber-100",
  processing: "border-cyan-400/20 bg-cyan-500/10 text-cyan-100",
  failed: "border-rose-400/20 bg-rose-500/10 text-rose-100"
};

export default function TranscriptTable({ transcripts, onDelete }) {
  const download = (path, filename) => {
    const token = localStorage.getItem("token");
    fetch(path, { headers: { Authorization: `Bearer ${token}` } })
      .then((res) => res.blob())
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
      });
  };

  return (
    <div className="rounded-[2rem] border border-white/10 bg-slate-950/65 p-5 backdrop-blur sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-amber-300">Transcript Vault</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">History and downloads</h2>
        </div>
        <p className="text-sm text-slate-400">{transcripts.length} saved item{transcripts.length === 1 ? "" : "s"}</p>
      </div>

      <div className="mt-6 space-y-4">
        {transcripts.map((item) => {
          const outputLanguage = item.target_language ? LANGUAGE_LABELS[item.target_language] || item.target_language : "Source";
          return (
            <article key={item.id} className="rounded-[1.75rem] border border-white/10 bg-slate-900/75 p-4 sm:p-5">
              <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-3">
                    <p className="truncate text-lg font-medium text-white">{item.title || "Transcript"}</p>
                    <span
                      className={`rounded-full border px-3 py-1 text-xs font-medium uppercase tracking-[0.2em] ${
                        STATUS_STYLES[item.status] || "border-white/10 bg-white/5 text-slate-200"
                      }`}
                    >
                      {item.status}
                    </span>
                  </div>
                  <p className="mt-2 text-sm text-slate-400">
                    Source: {LANGUAGE_LABELS[item.language] || item.language} | Output: {outputLanguage}
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => download(`/api/transcripts/${item.id}/download/txt`, `${item.id}.txt`)}
                    className="rounded-xl border border-white/10 px-3 py-2 text-sm text-slate-100 transition hover:bg-white/5"
                  >
                    TXT
                  </button>
                  <button
                    onClick={() => download(`/api/transcripts/${item.id}/download/pdf`, `${item.id}.pdf`)}
                    className="rounded-xl border border-white/10 px-3 py-2 text-sm text-slate-100 transition hover:bg-white/5"
                  >
                    PDF
                  </button>
                  <button
                    onClick={() => onDelete(item.id)}
                    className="rounded-xl bg-rose-500 px-3 py-2 text-sm font-medium text-white transition hover:bg-rose-400"
                  >
                    Delete
                  </button>
                </div>
              </div>

              <pre className="mt-4 max-h-72 overflow-auto whitespace-pre-wrap rounded-2xl border border-white/5 bg-slate-950/70 p-4 text-sm leading-6 text-slate-200">
                {item.transcript_text ||
                  (item.status === "queued"
                    ? "Large file queued for background processing. It will appear here when ready."
                    : "Processing transcript...")}
              </pre>
            </article>
          );
        })}
        {!transcripts.length && (
          <div className="rounded-[1.75rem] border border-dashed border-white/10 bg-white/5 p-8 text-center text-slate-300">
            No transcripts yet. Upload a file or start a live recording to see results here.
          </div>
        )}
      </div>
    </div>
  );
}
