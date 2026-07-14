import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { ticketsApi } from "@/api/endpoints";
import { Card } from "@/components/shared/Card";
import { MicrophoneIcon, PaperClipIcon, StopIcon } from "@heroicons/react/24/outline";

// The browser's free built-in speech recognizer. Real offline STT needs a
// heavy model server-side, so we do recognition client-side (zero-cost,
// works in Chrome/Edge) and send the resulting transcript to
// POST /api/tickets/voice, which runs it through the exact same AI +
// assignment pipeline as a typed ticket.
const SpeechRecognitionImpl: typeof window.SpeechRecognition | undefined =
  (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

export function RaiseTicketPage() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const recognitionRef = useRef<any>(null);

  const startVoice = () => {
    if (!SpeechRecognitionImpl) {
      setError("Voice input isn't supported in this browser — try Chrome or Edge, or just type your issue.");
      return;
    }
    const recognition = new SpeechRecognitionImpl();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onresult = (event: any) => {
      let transcript = "";
      for (let i = 0; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      setDescription(transcript);
    };
    recognition.onend = () => setIsRecording(false);
    recognition.start();
    recognitionRef.current = recognition;
    setIsRecording(true);
  };

  const stopVoice = () => {
    recognitionRef.current?.stop();
    setIsRecording(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("issue_title", title);
      formData.append("description", description);
      if (file) formData.append("attachment", file);

      const { data } = await ticketsApi.create(formData);
      navigate(`/tickets/${data.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not create the ticket. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">Raise a ticket</h2>
        <p className="text-sm text-muted">
          Describe the issue — our AI will classify it, set a priority, and assign the best available engineer automatically.
        </p>
      </div>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="text-xs text-muted">Issue title</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Laptop won't turn on"
              className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label className="text-xs text-muted">Description</label>
              {!isRecording ? (
                <button
                  type="button"
                  onClick={startVoice}
                  className="flex items-center gap-1 text-xs text-signal hover:underline"
                >
                  <MicrophoneIcon className="w-3.5 h-3.5" /> Speak instead
                </button>
              ) : (
                <button
                  type="button"
                  onClick={stopVoice}
                  className="flex items-center gap-1 text-xs text-ember hover:underline"
                >
                  <StopIcon className="w-3.5 h-3.5" /> Stop recording
                </button>
              )}
            </div>
            <textarea
              required
              rows={5}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what's happening, when it started, and who's affected…"
              className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
            />
            {isRecording && (
              <p className="text-xs text-ember mt-1 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-ember animate-pulse" /> Listening…
              </p>
            )}
          </div>

          <div>
            <label className="text-xs text-muted flex items-center gap-1.5">
              <PaperClipIcon className="w-3.5 h-3.5" /> Attach a screenshot, PDF, or image (optional)
            </label>
            <input
              type="file"
              accept="image/*,.pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="mt-1 w-full text-sm text-muted file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:bg-surface-2 file:text-primary file:text-xs hover:file:bg-steel"
            />
          </div>

          {error && <p className="text-xs text-ember">{error}</p>}

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-signal text-void font-medium rounded-lg py-2.5 text-sm hover:opacity-90 transition-opacity disabled:opacity-50"
          >
            {submitting ? "Analyzing & assigning…" : "Submit ticket"}
          </button>
        </form>
      </Card>
    </div>
  );
}
