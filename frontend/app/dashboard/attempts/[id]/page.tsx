"use client";

// Attempt detail (recruiter only): scorecard, full transcript, and the
// re-score / reset / delete actions.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ScorecardView, StatusBadge } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { Attempt } from "@/lib/types";

export default function AttemptDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const api = useApi();
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    try {
      setAttempt(await api.getAttempt(id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load attempt");
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function act(fn: () => Promise<Attempt>) {
    setBusy(true);
    setError("");
    try {
      setAttempt(await fn());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  if (!attempt) return <p>{error || "Loading…"}</p>;

  return (
    <section>
      <Link
        href={`/dashboard/interviews/${attempt.interview_id}`}
        className="text-sm text-slate-500 hover:underline"
      >
        ← Back to interview
      </Link>
      <div className="mt-2 flex items-center gap-3">
        <h1 className="text-2xl font-bold">{attempt.candidate_email}</h1>
        <StatusBadge status={attempt.status} />
      </div>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-4 flex gap-2">
        {["completed", "score_failed", "scored"].includes(attempt.status) && (
          <button
            disabled={busy}
            onClick={() => act(() => api.rescoreAttempt(id))}
            className="rounded-md border bg-white px-4 py-1.5 text-sm font-medium disabled:opacity-50"
          >
            Re-score
          </button>
        )}
        {["scored", "abandoned", "score_failed"].includes(attempt.status) && (
          <button
            disabled={busy}
            onClick={() => act(() => api.resetAttempt(id))}
            className="rounded-md border bg-white px-4 py-1.5 text-sm font-medium disabled:opacity-50"
          >
            Reset for retry
          </button>
        )}
        {attempt.status === "invited" && (
          <button
            disabled={busy}
            onClick={async () => {
              await api.deleteAttempt(id);
              router.push(`/dashboard/interviews/${attempt.interview_id}`);
            }}
            className="rounded-md border bg-white px-4 py-1.5 text-sm font-medium text-red-600 disabled:opacity-50"
          >
            Delete invite
          </button>
        )}
      </div>

      {attempt.result && (
        <div className="mt-6">
          <ScorecardView result={attempt.result} />
        </div>
      )}

      <h2 className="mt-8 font-semibold">Transcript</h2>
      <div className="mt-3 space-y-3">
        {(attempt.transcript ?? []).length === 0 && (
          <p className="text-sm text-slate-600">No transcript yet.</p>
        )}
        {(attempt.transcript ?? []).map((turn, i) => (
          <div
            key={i}
            className={`max-w-[85%] rounded-lg p-3 text-sm ${
              turn.speaker === "interviewer"
                ? "bg-white border"
                : "ml-auto bg-slate-900 text-white"
            }`}
          >
            <span className="mb-1 block text-xs font-semibold uppercase tracking-wide opacity-60">
              {turn.speaker}
            </span>
            {turn.text}
          </div>
        ))}
      </div>
    </section>
  );
}
