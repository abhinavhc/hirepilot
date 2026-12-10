"use client";

// Recruiter dashboard: create your company workspace (first visit), then
// build interviews and see them listed with attempt counts.
import Link from "next/link";
import { useEffect, useState } from "react";
import { useApi } from "@/lib/api";
import type { Company, Interview, Question } from "@/lib/types";

export default function DashboardPage() {
  const api = useApi();
  const [company, setCompany] = useState<Company | null>(null);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Company form
  const [companyName, setCompanyName] = useState("");

  // Interview builder form
  const [title, setTitle] = useState("");
  const [role, setRole] = useState("");
  const [timeLimit, setTimeLimit] = useState(15);
  const [questions, setQuestions] = useState<Question[]>([{ text: "", rubric: "" }]);

  async function load() {
    try {
      const me = await api.me();
      setCompany(me.company);
      if (me.company) setInterviews(await api.listInterviews());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onCreateCompany() {
    try {
      setCompany(await api.createCompany(companyName));
      setInterviews([]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create company");
    }
  }

  async function onCreateInterview() {
    try {
      const clean = questions
        .filter((q) => q.text.trim())
        .map((q) => ({ text: q.text.trim(), rubric: q.rubric?.trim() || null }));
      await api.createInterview({
        title,
        role,
        questions: clean,
        time_limit_minutes: timeLimit,
      });
      setTitle("");
      setRole("");
      setQuestions([{ text: "", rubric: "" }]);
      setInterviews(await api.listInterviews());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create interview");
    }
  }

  if (loading) return <p>Loading…</p>;

  if (!company) {
    return (
      <section className="mx-auto max-w-md rounded-lg border bg-white p-6">
        <h1 className="text-xl font-bold">Create your company workspace</h1>
        <p className="mt-1 text-sm text-slate-600">
          This is the workspace your interviews and candidates will live in.
        </p>
        {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        <input
          className="mt-4 w-full rounded-md border px-3 py-2"
          placeholder="Company name"
          value={companyName}
          onChange={(e) => setCompanyName(e.target.value)}
        />
        <button
          onClick={onCreateCompany}
          className="mt-3 w-full rounded-md bg-slate-900 py-2 font-medium text-white"
        >
          Create workspace
        </button>
      </section>
    );
  }

  return (
    <section>
      <h1 className="text-2xl font-bold">{company.name}</h1>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      <div className="mt-6 rounded-lg border bg-white p-6">
        <h2 className="font-semibold">Build a new interview</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <input
            className="rounded-md border px-3 py-2"
            placeholder="Interview title (e.g. Frontend screen)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <input
            className="rounded-md border px-3 py-2"
            placeholder="Role (e.g. Frontend Developer)"
            value={role}
            onChange={(e) => setRole(e.target.value)}
          />
        </div>
        <label className="mt-3 block text-sm">
          Time limit (minutes, 5–60)
          <input
            type="number"
            min={5}
            max={60}
            className="ml-2 w-24 rounded-md border px-2 py-1"
            value={timeLimit}
            onChange={(e) => setTimeLimit(Number(e.target.value))}
          />
        </label>

        <div className="mt-4 space-y-3">
          {questions.map((q, i) => (
            <div key={i} className="rounded-md border p-3">
              <input
                className="w-full rounded-md border px-3 py-2"
                placeholder={`Question ${i + 1}`}
                maxLength={300}
                value={q.text}
                onChange={(e) => {
                  const next = [...questions];
                  next[i] = { ...next[i], text: e.target.value };
                  setQuestions(next);
                }}
              />
              <input
                className="mt-2 w-full rounded-md border px-3 py-2 text-sm"
                placeholder="Scoring rubric (optional) — what a great answer contains"
                maxLength={500}
                value={q.rubric ?? ""}
                onChange={(e) => {
                  const next = [...questions];
                  next[i] = { ...next[i], rubric: e.target.value };
                  setQuestions(next);
                }}
              />
            </div>
          ))}
        </div>
        {questions.length < 10 && (
          <button
            onClick={() => setQuestions([...questions, { text: "", rubric: "" }])}
            className="mt-3 text-sm font-medium text-slate-700 underline"
          >
            + Add question
          </button>
        )}
        <button
          onClick={onCreateInterview}
          className="mt-4 block rounded-md bg-slate-900 px-5 py-2 font-medium text-white"
        >
          Create interview
        </button>
      </div>

      <h2 className="mt-8 font-semibold">Your interviews</h2>
      <div className="mt-3 space-y-3">
        {interviews.length === 0 && (
          <p className="text-sm text-slate-600">No interviews yet — build your first one above.</p>
        )}
        {interviews.map((interview) => (
          <Link
            key={interview.id}
            href={`/dashboard/interviews/${interview.id}`}
            className="block rounded-lg border bg-white p-4 hover:border-slate-400"
          >
            <div className="flex items-center justify-between">
              <span className="font-medium">{interview.title}</span>
              <span className="text-sm text-slate-500">
                {interview.attempt_count ?? 0} candidate(s)
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              {interview.role} · {interview.questions.length} question(s) ·{" "}
              {interview.time_limit_minutes} min
            </p>
          </Link>
        ))}
      </div>
    </section>
  );
}
