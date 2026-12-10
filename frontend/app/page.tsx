import Link from "next/link";

export default function LandingPage() {
  return (
    <section className="py-16 text-center">
      <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
        AI voice interviews,
        <br />
        from invite to scorecard.
      </h1>
      <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-600">
        Recruiters define the questions and rubrics. Candidates have a natural
        spoken conversation with an AI interviewer. HirePilot transcribes it,
        scores it against your rubric, and hands you a structured
        recommendation.
      </p>
      <div className="mt-8 flex justify-center gap-3">
        <Link
          href="/dashboard"
          className="rounded-md bg-slate-900 px-5 py-2.5 font-medium text-white"
        >
          I&apos;m hiring
        </Link>
        <Link
          href="/my-interviews"
          className="rounded-md border border-slate-300 bg-white px-5 py-2.5 font-medium"
        >
          I was invited
        </Link>
      </div>
      <div className="mx-auto mt-14 grid max-w-4xl gap-4 text-left sm:grid-cols-3">
        {[
          ["Consistent", "Every candidate gets the same questions, in the same order."],
          ["Any time", "Candidates interview when it suits them — no scheduling ping-pong."],
          ["Structured", "Scores, strengths and growth areas, not gut feelings."],
        ].map(([title, body]) => (
          <div key={title} className="rounded-lg border bg-white p-5">
            <h2 className="font-semibold">{title}</h2>
            <p className="mt-1 text-sm text-slate-600">{body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
