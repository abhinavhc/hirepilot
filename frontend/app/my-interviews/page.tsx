"use client";

// Candidate portal: every interview invited to one of your verified
// emails. Scores and transcripts are never shown here.
import Link from "next/link";
import { useEffect, useState } from "react";
import { StatusBadge } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { Attempt } from "@/lib/types";

export default function MyInterviewsPage() {
  const api = useApi();
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .myAttempts()
      .then(setAttempts)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (loading) return <p>Loading…</p>;

  return (
    <section>
      <h1 className="text-2xl font-bold">My interviews</h1>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
      <div className="mt-5 space-y-3">
        {attempts.length === 0 && (
          <p className="text-sm text-slate-600">
            No interviews assigned to your email yet. Make sure you signed in
            with the exact email the recruiter invited.
          </p>
        )}
        {attempts.map((attempt) => (
          <div
            key={attempt.id}
            className="flex items-center justify-between rounded-lg border bg-white p-4"
          >
            <div>
              <p className="font-medium">{attempt.interview_title}</p>
              <p className="text-sm text-slate-600">
                {attempt.company_name} · {attempt.role}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <StatusBadge status={attempt.status} />
              {attempt.status === "invited" && (
                <Link
                  href={`/interview/${attempt.id}`}
                  className="rounded-md bg-slate-900 px-4 py-1.5 text-sm font-medium text-white"
                >
                  Start
                </Link>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
