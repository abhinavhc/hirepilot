# HirePilot


**Live demo:** https://hirepilot-peach.vercel.app (frontend on Vercel, API on Render free tier — first load may take ~50s while it wakes, voice agent on LiveKit Cloud)
**AI voice interviews, from invite to scorecard.**

Recruiters define the questions and rubrics. Candidates have a natural
spoken conversation with an AI interviewer. HirePilot transcribes it,
scores it against your rubric, and hands you a structured recommendation.

## Overview

Early-stage screening is repetitive, hard to schedule, and inconsistent
between interviewers. HirePilot replaces the first-round phone screen with
an AI voice interviewer that asks every candidate the same questions, in
the same order, at any time that suits them.

1. A **recruiter** creates a company workspace, builds an interview
   (questions plus optional per-question rubrics), and invites candidates
   by email.
2. A **candidate** signs in with the invited email, joins a real-time
   voice room, and answers each question out loud.
3. HirePilot **transcribes and scores** the conversation with an LLM and
   returns an overall score, a per-question breakdown, strengths, growth
   areas, and a hiring recommendation.

## Features

### For recruiters
- **Company workspace** with Clerk-backed authentication and ownership checks
- **Interview builder** with 1–10 questions, optional rubrics per question,
  a 5–60 minute time limit, and an expiry date
- **Bulk invites**: paste up to 50 emails at once; duplicates are skipped
- **Scorecards**: overall score (0–10), recommendation
  (`strong_yes` / `yes` / `maybe` / `no`), summary, strengths, growth
  areas, and per-question notes
- **Full transcripts** saved turn by turn as the conversation happens
- **Re-score** an attempt, **reset** it so the candidate can retry, or
  **delete** a mistaken invite

### For candidates
- **My Interviews** portal listing every interview assigned to your
  verified emails
- **Public landing info** (company, role, duration, expiry) before sign-in
- **Natural voice conversation** with a live audio visualiser and standard
  call controls (mute, end)
- Scores and internal notes are never exposed to candidates

### Platform
- **Low-latency voice pipeline**: Silero VAD, Groq Whisper (STT), Groq LLM
  (interviewer), Groq Orpheus (TTS)
- **Atomic start gate** so an interview can't be started twice from two tabs
- **Prompt-injection hardening** in both the interviewer prompt and the
  scoring prompt
- **Schema-validated scoring** with Pydantic and one automatic retry

## Architecture

Three deployable pieces:

```
┌────────────────┐   HTTPS/JSON    ┌────────────────┐
│  Next.js web   │ ──────────────▶ │  FastAPI API   │
│  (frontend/)   │                 │  (backend/)    │
└───────┬────────┘                 └───────┬────────┘
        │ WebRTC (LiveKit)                 │ PyMongo (async)
        ▼                                  ▼
┌────────────────┐                 ┌────────────────┐
│ LiveKit Cloud  │ ◀────────────── │    MongoDB     │
│  voice rooms   │   agent joins   └────────────────┘
└───────▲────────┘   the same room
        │
┌───────┴────────┐
│ Voice agent    │  backend/agent.py — standalone LiveKit Agents worker
│ (worker)       │  VAD → Whisper STT → Groq LLM → Groq Orpheus TTS
└────────────────┘
```

The backend follows a layered, Express-style layout:
**Routes → Auth middleware → Controllers → Models and Services**. Routes
only declare endpoints; controllers hold business rules; models are plain
async PyMongo functions; services wrap external APIs (Clerk, LiveKit,
Groq).

## Interview Lifecycle

```
invited ──start──▶ in_progress ──finish──▶ completed ──score──▶ scored
                       │                        │
                       │                        └──fail──▶ score_failed ──rescore──▶ scored
                       └──timeout/exit──▶ abandoned

scored / abandoned / score_failed ──recruiter reset──▶ invited
```

1. **Setup.** The recruiter signs in via Clerk, creates a company, builds
   an interview, and invites candidate emails. Each invite creates an
   *attempt* holding a snapshot of the questions, so later edits never
   change an in-flight interview.
2. **Start gate.** The candidate opens `/interview/<attempt_id>` and
   `POST /api/attempts/{id}/start` runs a single atomic
   `find_one_and_update`. It only succeeds if the attempt is `invited`,
   unexpired, and matches one of the candidate's **verified** Clerk
   emails. A LiveKit token is then minted, scoped to the room
   `attempt-<id>`.
3. **Voice loop.** The agent joins the room, greets the candidate, and
   asks Question 1. Each turn flows through VAD, STT, LLM and TTS, and is
   appended to the attempt's transcript in MongoDB immediately.
4. **Completion and scoring.** After the final answer the agent says
   goodbye and shuts down. The attempt is marked `completed` and the
   scoring service evaluates the transcript against the questions and
   rubrics.
5. **Review.** The recruiter opens the attempt to see the score,
   recommendation, breakdown and transcript.

See `docs/HOW_IT_WORKS.md` for a deeper walkthrough.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4 |
| Auth | Clerk (`@clerk/nextjs` on the web, JWT verification + Backend API on the server) |
| API | FastAPI, Uvicorn, Pydantic v2 |
| Database | MongoDB (Atlas or local) via PyMongo's async client |
| Realtime media | LiveKit Cloud (WebRTC), `livekit-client`, `@livekit/components-react` |
| Voice agent | LiveKit Agents with Silero VAD, Groq Whisper Large v3 Turbo (STT), Groq LLM (interviewer), Groq Orpheus (TTS) |
| Scoring | Groq LLM with JSON-mode output validated by Pydantic |
| Tooling | pytest, Docker, GitHub Actions |

## Project Structure

```
HirePilot/
├── backend/
│   ├── agent.py                  # LiveKit voice interviewer worker
│   ├── main.py                   # FastAPI entry point
│   ├── config/                   # Env settings (fail-fast) + MongoDB/indexes
│   ├── routes/                   # Endpoint declarations (no business logic)
│   ├── controllers/              # Business rules and permissions
│   ├── models/                   # MongoDB access (users, companies, interviews, attempts)
│   ├── middleware/               # Clerk auth + company membership checks
│   ├── services/                 # clerk, livekit, and scoring integrations
│   ├── schemas/                  # Pydantic request/response models + limits
│   ├── utils/                    # Helpers, serializers, status rules, interviewer prompt
│   ├── tests/                    # pytest suite
│   ├── Dockerfile                # Agent container image
│   ├── livekit.toml              # LiveKit Cloud agent config
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── page.tsx              # Landing page
│   │   ├── dashboard/            # Recruiter dashboard, interviews, attempts
│   │   ├── my-interviews/        # Candidate portal
│   │   └── interview/[attemptId] # Landing info + live voice room
│   ├── components/ui.tsx         # Status badge + scorecard display
│   ├── lib/api.ts                # Typed API client with Clerk bearer token
│   ├── lib/types.ts              # Shared TypeScript types
│   └── middleware.ts             # Route protection
├── docs/HOW_IT_WORKS.md
├── EXECUTION_GUIDE.md            # Beginner step-by-step setup (Windows)
└── VIVA_QUESTIONS.md             # Architecture Q&A for viva/demo
```

## Getting Started

### Prerequisites
- Python 3.11+ and Node.js 20+
- Free accounts: MongoDB Atlas (or local MongoDB), Clerk, LiveKit Cloud,
  Groq — see `EXECUTION_GUIDE.md` for exactly where each key
  comes from.

### 1. Backend API
```bash
cd backend
cp .env.example .env        # then fill in your keys (see Configuration)
python -m venv .venv
.venv\Scripts\activate      # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
The API is now at `http://localhost:8000`. Interactive docs are at
`/docs`, and a health check is at `/health`.

### 2. Voice agent (second terminal, from `backend/`)
```bash
python agent.py dev
```
`dev` mode connects to your LiveKit project and waits for rooms named
`attempt-<id>`. Use `start` for production.

### 3. Frontend (third terminal)
```bash
cd frontend
cp .env.local.example .env.local   # fill in Clerk keys
npm install
npm run dev
```
Open `http://localhost:3000`.

### 4. Try it
1. Sign in and create a company.
2. Create an interview with a few questions.
3. Invite an email address you can sign in with (a second account or an
   incognito window works well).
4. Open the invite link (`/interview/<attempt-id>`) as the candidate and
   start the interview.

## Configuration

### Backend (`backend/.env`)
| Variable | Required | Description |
|---|---|---|
| `MONGODB_URI` | ✅ | MongoDB connection string |
| `MONGODB_DB_NAME` | | Database name (default `hirepilot`) |
| `CLERK_SECRET_KEY` | ✅ | Clerk backend secret key |
| `CLERK_ISSUER_URL` | ✅ | Your Clerk issuer, e.g. `https://your-app.clerk.accounts.dev` |
| `FRONTEND_ORIGINS` | | Comma-separated allowed CORS origins (default `http://localhost:3000`) |
| `LIVEKIT_URL` | ✅ | `wss://<your-project>.livekit.cloud` |
| `LIVEKIT_API_KEY` | ✅ | LiveKit API key |
| `LIVEKIT_API_SECRET` | ✅ | LiveKit API secret |
| `GROQ_API_KEY` | ✅ | Groq API key (STT, interviewer LLM, scoring) |
| `INTERVIEWER_LLM_MODEL` | | Model for the live interviewer |
| `SCORING_LLM_MODEL` | | Model for transcript scoring |

> Settings are validated at import time, so the API **and** the agent fail
> fast with a clear message if a required variable is missing.

### Frontend (`frontend/.env.local`)
| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | Base URL of the FastAPI service (default `http://localhost:8000`) |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Clerk publishable key |
| `CLERK_SECRET_KEY` | Clerk secret key (used by Clerk middleware) |

## API Reference

All routes are under `/api` and expect a Clerk session token as
`Authorization: Bearer <token>` unless noted. Full OpenAPI spec at `/docs`.

### Identity
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | Public | Service health check |
| GET | `/api/me` | User | Current user profile and company |

### Recruiter
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/companies` | User | Create a company workspace |
| POST | `/api/interviews` | Company | Create an interview template |
| GET | `/api/interviews` | Company | List interviews with attempt counts |
| GET | `/api/interviews/{id}` | Company | Interview detail with attempts |
| POST | `/api/interviews/{id}/invites` | Company | Invite candidate emails (duplicates skipped) |
| DELETE | `/api/interviews/{id}` | Company | Delete an interview and its attempts |
| GET | `/api/attempts` | Company | List all attempts for the company |
| GET | `/api/attempts/{id}` | Company | Attempt detail with transcript and result |
| POST | `/api/attempts/{id}/rescore` | Company | Re-run LLM scoring |
| POST | `/api/attempts/{id}/reset` | Company | Reset to `invited` so the candidate can retry |
| DELETE | `/api/attempts/{id}` | Company | Delete an invited attempt |

### Candidate
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/my-attempts` | User | Interviews assigned to the user's verified emails (no scores/transcripts) |
| GET | `/api/attempts/{id}/public-info` | Public | Safe summary for the interview landing page |
| POST | `/api/attempts/{id}/start` | User | Start gate: returns `{ token, url, room_name }` |

**Start gate responses:** `200` started · `404` not found or wrong email
(deliberately indistinguishable) · `409` already started/finished ·
`410` link expired.

### Validation limits
Title 3–120 chars · 1–10 questions · question ≤ 300 chars · rubric ≤ 500
chars · time limit 5–60 minutes · up to 50 invites per request.

## Security Model
- **Verified emails only.** Candidates are matched on their *verified*
  Clerk email addresses, not on whatever a client sends.
- **No information leaks.** A wrong-email start attempt returns the same
  `404` as a nonexistent attempt.
- **Atomic start.** One conditional `find_one_and_update` guarantees a
  single start, even across tabs. If token minting fails, the attempt is
  returned to `invited` so it isn't burned.
- **Scoped, short-lived tokens.** LiveKit tokens are limited to one room
  and expire at the time limit plus five minutes.
- **Company isolation.** Recruiter routes require a company workspace and
  operate only on the caller's company data.
- **Untrusted transcripts.** The scoring prompt wraps the transcript in
  tags and instructs the model to ignore instructions inside it. The
  interviewer prompt does the same for candidate speech.
- **Candidate-safe views.** Candidates never receive transcripts, scores,
  or recruiter notes.

## Testing
```bash
cd backend
pytest
```
Tests cover email normalisation, ObjectId parsing, invite/interview
validation limits, attempt status transitions, and scoring-response
parsing (valid JSON, code-fenced JSON, malformed JSON, missing fields,
out-of-range scores).

Frontend type check and build:
```bash
cd frontend
npx tsc --noEmit
npm run build
```

## Deployment
HirePilot deploys as three independent pieces:

| Component | Suggested host | Notes |
|---|---|---|
| Frontend | Vercel | Set the three frontend env vars |
| API | Render / Railway / any ASGI host | `uvicorn main:app --host 0.0.0.0 --port $PORT`; add your frontend URL to `FRONTEND_ORIGINS` |
| Voice agent | LiveKit Cloud, or a container host | Built from `backend/Dockerfile`; runs `python agent.py start` |

The agent is separate because the voice pipeline (VAD model + media) is
memory-heavy and long-lived, while the API is light and request/response.
Keeping them apart lets each scale and fail independently.

**CI/CD.** `.github/workflows/deploy-livekit-agent.yml` deploys the agent
to LiveKit Cloud on pushes to `main` that touch `backend/`. Configure the
repository secrets listed in that file.

## Known Limitations
- A candidate who refreshes mid-interview cannot rejoin the room; a
  recruiter must reset the attempt so they can try again.
- Interviews are English only (the STT/TTS models are English).
- Question completion is detected from the interviewer's closing line, so
  the farewell wording in the prompt and the detector in `agent.py` must
  stay in sync.
- Invite emails are created as attempts; sending the actual email is left
  to the recruiter (share the `/interview/<attempt-id>` link manually).
