// Small shared UI pieces: status badge + scorecard display.
import type { AttemptStatus, Scorecard } from "@/lib/types";

const STATUS_STYLES: Record<AttemptStatus, string> = {
  invited: "bg-slate-100 text-slate-700",
  in_progress: "bg-amber-100 text-amber-800",
  completed: "bg-sky-100 text-sky-800",
  abandoned: "bg-red-100 text-red-700",
  scored: "bg-emerald-100 text-emerald-800",
  score_failed: "bg-red-100 text-red-700",
};

export function StatusBadge({ status }: { status: AttemptStatus }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_STYLES[status]}`}>
      {status.replace("_", " ")}
    </span>
  );
}

export function ScorecardView({ result }: { result: Scorecard }) {
  return (
    <div className="rounded-lg border bg-white p-6">
      <div className="flex items-baseline gap-4">
        <span className="text-4xl font-bold">{result.overall_score.toFixed(1)}</span>
        <span className="text-slate-500">/ 10</span>
        <span className="rounded-full bg-slate-900 px-3 py-1 text-sm font-medium text-white">
          {result.recommendation.replace("_", " ")}
        </span>
      </div>
      <p className="mt-4 text-slate-700">{result.summary}</p>
      <div className="mt-5 grid gap-5 sm:grid-cols-2">
        <div>
          <h3 className="font-semibold">Strengths</h3>
          <ul className="mt-1 list-disc pl-5 text-sm text-slate-700">
            {result.strengths.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="font-semibold">Growth areas</h3>
          <ul className="mt-1 list-disc pl-5 text-sm text-slate-700">
            {result.growth_areas.map((g) => (
              <li key={g}>{g}</li>
            ))}
          </ul>
        </div>
      </div>
      <h3 className="mt-5 font-semibold">Per-question breakdown</h3>
      <div className="mt-2 space-y-2">
        {result.per_question.map((q) => (
          <div key={q.question_index} className="rounded-md border p-3 text-sm">
            <span className="font-medium">
              Question {q.question_index + 1} — {q.score.toFixed(1)}/10
            </span>
            <p className="mt-1 text-slate-600">{q.notes}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
