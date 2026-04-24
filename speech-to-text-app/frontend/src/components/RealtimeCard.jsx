import { useEffect, useRef, useState } from "react";
import { LANGUAGES } from "../constants/languages";
import api from "../lib/api";
import { useAuth } from "../store/auth";

export default function RealtimeCard({ onTranscriptSaved }) {
  const { token } = useAuth();
  const [language, setLanguage] = useState("en");
  const [isRecording, setIsRecording] = useState(false);
  const [isFinalizing, setIsFinalizing] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState("");
  const mediaRecorderRef = useRef(null);
  const recordedChunksRef = useRef([]);
  const streamRef = useRef(null);
  const socketRef = useRef(null);
  const audioContextRef = useRef(null);

  const cleanupMedia = () => {
    mediaRecorderRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    audioContextRef.current?.close();
    audioContextRef.current = null;
  };

  useEffect(() => {
    return () => {
      socketRef.current?.close();
      cleanupMedia();
    };
  }, []);

  const getSupportedMimeType = () => {
    const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
    return candidates.find((type) => window.MediaRecorder?.isTypeSupported?.(type)) || "";
  };

  const start = async () => {
    try {
      setError("");
      const baseWsUrl =
        import.meta.env.VITE_WS_URL ||
        `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}/ws/transcribe`;
      const wsUrl = `${baseWsUrl}?token=${token}&language=${language}`;
      const socket = new WebSocket(wsUrl);
      socketRef.current = socket;

      await new Promise((resolve, reject) => {
        socket.onopen = resolve;
        socket.onerror = () => reject(new Error("Unable to connect to realtime transcription service."));
      });

      socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "partial" || data.type === "final") {
          setTranscript(data.text);
          if (data.type === "final") {
            onTranscriptSaved?.();
          }
        }
        if (data.type === "error") {
          setError(data.message || "Realtime transcription failed.");
        }
      };

      socket.onclose = () => {
        setIsRecording(false);
        cleanupMedia();
      };

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const audioContext = new AudioContext();
      audioContextRef.current = audioContext;
      const source = audioContext.createMediaStreamSource(stream);
      const analyser = audioContext.createAnalyser();
      source.connect(analyser);

      const mimeType = getSupportedMimeType();
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;
      recordedChunksRef.current = [];
      recorder.ondataavailable = async (event) => {
        if (event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
        if (event.data.size > 0 && socket.readyState === WebSocket.OPEN) {
          socket.send(await event.data.arrayBuffer());
        }
      };
      recorder.onerror = () => {
        setError("Unable to record audio in this browser.");
        setIsRecording(false);
        cleanupMedia();
      };
      recorder.start(6000);
      setTranscript("");
      setIsRecording(true);
    } catch (err) {
      socketRef.current?.close();
      cleanupMedia();
      setIsRecording(false);
      setError(err.message || "Unable to start microphone recording.");
    }
  };

  const stop = async () => {
    const recorder = mediaRecorderRef.current;
    const mimeType = recorder?.mimeType || "audio/webm";
    const stopped = recorder
      ? new Promise((resolve) => {
          recorder.onstop = resolve;
          recorder.stop();
        })
      : Promise.resolve();
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ event: "stop" }));
    }
    cleanupMedia();
    setIsRecording(false);
    await stopped;

    if (!recordedChunksRef.current.length) {
      return;
    }

    try {
      setIsFinalizing(true);
      setError("");
      const extension = mimeType.includes("mp4") ? "m4a" : "webm";
      const blob = new Blob(recordedChunksRef.current, { type: mimeType });
      const file = new File([blob], `microphone-session.${extension}`, { type: mimeType });
      const form = new FormData();
      form.append("file", file);
      form.append("language", language);
      form.append("source", "microphone");
      form.append("sync", "true");
      form.append("title", `Live recording ${new Date().toLocaleString()}`);
      await api.post("/audio/upload", form, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      recordedChunksRef.current = [];
      setTranscript("Final transcript saved from the full microphone session.");
      onTranscriptSaved?.();
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Failed to upload the full recording.");
    } finally {
      setIsFinalizing(false);
    }
  };

  return (
    <div className="rounded-[2rem] border border-white/10 bg-slate-950/65 p-5 backdrop-blur sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-emerald-300">Realtime Mode</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">Microphone transcription</h2>
          <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">
            Stream live audio, watch partial text appear, and save the full transcript automatically when recording stops.
          </p>
        </div>
        <label className="block min-w-[220px]">
          <span className="mb-2 block text-sm font-medium text-slate-200">Realtime language</span>
          <select
            className="w-full rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-3 text-white outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-400/20"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            disabled={isRecording}
          >
            {LANGUAGES.map((item) => (
              <option key={item.code} value={item.code}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <button
          onClick={start}
          disabled={isRecording || isFinalizing}
          className="rounded-2xl bg-emerald-400 px-5 py-3 font-semibold text-slate-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-60"
        >
          Start Recording
        </button>
        <button
          onClick={stop}
          disabled={!isRecording || isFinalizing}
          className="rounded-2xl bg-rose-500 px-5 py-3 font-semibold text-white transition hover:bg-rose-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isFinalizing ? "Finalizing..." : "Stop & Save"}
        </button>
      </div>

      <textarea
        className="mt-5 min-h-48 w-full rounded-[1.75rem] border border-white/10 bg-slate-950/85 p-4 text-sm leading-6 text-slate-100 outline-none"
        value={transcript}
        readOnly
        placeholder="Realtime transcript will appear here. The final saved version is generated from the full recording after you stop."
      />
      {error && <p className="mt-3 text-sm text-rose-300">{error}</p>}
    </div>
  );
}
