"use client";

// Interview detail: questions, bulk invite box, and every candidate
// attempt with its status. Click an attempt for the full scorecard.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { StatusBadge } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { Interview } from "@/lib/types";

export default function InterviewDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const api = useApi();
  const [interview, setInterview] = useState<Interview | null>(null);
  const [emailsText, setEmailsText] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      setInterview(await api.getInterview(id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load interview");
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function onInvite() {
    const emails = emailsText
      .split(/[\s,;]+/)
      .map((e) => e.trim())
      .filter(Boolean)
      .slice(0, 50);
    try {
      const res = await api.invite(id, emails);
      setNotice(
        `Invited ${res.invited.length} candidate(s).` +
          (res.skipped_duplicates.length
            ? ` Skipped duplicates: ${res.skipped_duplicates.join(", ")}`
            : ""),
      );
      setEmailsText("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invite failed");
    }
  }

  async function onDelete() {
    if (!confirm("Delete this interview and all its attempts?")) return;
    await api.deleteInterview(id);
    router.push("/dashboard");
  }

  if (!interview) return <p>{error || "Loading…"}</p>;

  return (
    <section>
      <Link href="/dashboard" className="text-sm text-slate-500 hover:underline">
        ← Dashboard
      </Link>
      <div className="mt-2 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">{interview.title}</h1>
          <p className="text-sm text-slate-600">
            {interview.role} · {interview.time_limit_minutes} min limit
            {interview.expires_at &&
              ` · expires ${new Date(interview.expires_at).toLocaleDateString()}`}
          </p>
        </div>
        <button onClick={onDelete} className="text-sm text-red-600 hover:underline">
          Delete interview
        </button>
      </div>

      <div className="mt-6 rounded-lg border bg-white p-5">
        <h2 className="font-semibold">Questions</h2>
        <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm">
          {interview.questions.map((q, i) => (
            <li key={i}>
              {q.text}
              {q.rubric && <span className="block text-slate-500">Rubric: {q.rubric}</span>}
            </li>
          ))}
        </ol>
      </div>

      <div className="mt-6 rounded-lg border bg-white p-5">
        <h2 className="font-semibold">Invite candidates</h2>
        <p className="mt-1 text-sm text-slate-600">
          Paste up to 50 email addresses (one per line, or comma-separated).
          Duplicates are skipped automatically. Share each candidate their
          interview link: <code>/interview/&lt;attempt-id&gt;</code>
        </p>
        <textarea
          className="mt-3 w-full rounded-md border px-3 py-2 text-sm"
          rows={4}
          placeholder={"alice@example.com\nbob@example.com"}
          value={emailsText}
          onChange={(e) => setEmailsText(e.target.value)}
        />
        {notice && <p className="mt-2 text-sm text-emerald-700">{notice}</p>}
        {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
        <button
          onClick={onInvite}
          className="mt-3 rounded-md bg-slate-900 px-5 py-2 font-medium text-white"
        >
          Send invites
        </button>
      </div>

      <h2 className="mt-8 font-semibold">Candidates</h2>
      <div className="mt-3 space-y-3">
        {(interview.attempts ?? []).length === 0 && (
          <p className="text-sm text-slate-600">No candidates invited yet.</p>
        )}
        {(interview.attempts ?? []).map((attempt) => (
          <Link
            key={attempt.id}
            href={`/dashboard/attempts/${attempt.id}`}
            className="flex items-center justify-between rounded-lg border bg-white p-4 hover:border-slate-400"
          >
            <span className="text-sm">
              {attempt.candidate_email}
              <span className="block text-xs text-slate-500">
                Link: /interview/{attempt.id}
              </span>
            </span>
            <span className="flex items-center gap-3">
              {attempt.result && (
                <span className="font-semibold">
                  {attempt.result.overall_score.toFixed(1)}/10
                </span>
              )}
              <StatusBadge status={attempt.status} />
            </span>
          </Link>
        ))}
      </div>
    </section>
  );
}
