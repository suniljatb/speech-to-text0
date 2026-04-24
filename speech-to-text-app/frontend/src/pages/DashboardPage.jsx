import { useEffect, useState } from "react";
import { io } from "socket.io-client";
import RealtimeCard from "../components/RealtimeCard";
import TranscriptTable from "../components/TranscriptTable";
import UploadCard from "../components/UploadCard";
import api from "../lib/api";
import { useAuth } from "../store/auth";

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [transcripts, setTranscripts] = useState([]);
  const [error, setError] = useState("");

  const loadTranscripts = async () => {
    try {
      const { data } = await api.get("/transcripts");
      setTranscripts(data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load transcripts");
    }
  };

  useEffect(() => {
    loadTranscripts();
  }, []);

  useEffect(() => {
    const socket = io(import.meta.env.VITE_SOCKET_URL || window.location.origin, {
      transports: ["websocket"]
    });
    socket.on("connect", () => {
      socket.emit("register", { userId: user.id });
    });
    socket.on("transcript:completed", (transcript) => {
      setTranscripts((current) => [transcript, ...current.filter((item) => item.id !== transcript.id)]);
    });
    return () => socket.close();
  }, [user.id]);

  const onUpload = async ({ file, language, targetLanguage, source = "upload", title = "", sync = false }) => {
    const form = new FormData();
    form.append("file", file);
    form.append("language", language);
    form.append("source", source);
    form.append("sync", sync ? "true" : "false");
    if (targetLanguage && targetLanguage !== "source") {
      form.append("target_language", targetLanguage);
    }
    if (title) {
      form.append("title", title);
    }
    await api.post("/audio/upload", form, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    await loadTranscripts();
  };

  const onDelete = async (id) => {
    await api.delete(`/transcripts/${id}`);
    await loadTranscripts();
  };

  const metrics = [
    { label: "Total transcripts", value: transcripts.length },
    { label: "Completed", value: transcripts.filter((item) => item.status === "completed").length },
    { label: "In queue", value: transcripts.filter((item) => ["queued", "processing"].includes(item.status)).length }
  ];

  return (
    <div className="min-h-screen px-4 py-5 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="rounded-[2rem] border border-white/10 bg-white/5 p-5 backdrop-blur sm:p-6">
          <div className="flex flex-col gap-6 xl:flex-row xl:items-end xl:justify-between">
            <div>
              <p className="text-sm uppercase tracking-[0.35em] text-cyan-300">Speech AI Workspace</p>
              <h1 className="mt-2 text-3xl font-semibold tracking-tight text-white sm:text-5xl">Hello, {user.name}</h1>
              <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">
                Upload large audio, run live microphone transcription, and convert transcripts to English without losing track of job status.
              </p>
            </div>
            <button
              onClick={logout}
              className="rounded-2xl border border-white/10 px-4 py-3 text-sm font-medium text-white transition hover:bg-white/5"
            >
              Logout
            </button>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            {metrics.map((item) => (
              <div key={item.label} className="rounded-3xl border border-white/10 bg-slate-950/60 p-4">
                <p className="text-sm text-slate-400">{item.label}</p>
                <p className="mt-2 text-3xl font-semibold text-white">{item.value}</p>
              </div>
            ))}
          </div>
        </header>

        <main className="mt-6 grid gap-6 2xl:grid-cols-[1.05fr,0.95fr]">
          <section className="space-y-6">
            <UploadCard onUpload={onUpload} />
            <RealtimeCard onTranscriptSaved={loadTranscripts} />
          </section>
          <section>
            <TranscriptTable transcripts={transcripts} onDelete={onDelete} />
          </section>
        </main>

        {error && <p className="mt-4 text-sm text-rose-300">{error}</p>}
      </div>
    </div>
  );
}
