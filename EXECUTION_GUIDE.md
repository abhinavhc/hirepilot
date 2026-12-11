# HirePilot – Execution Guide (Windows, beginner)

You will create **five free accounts**, copy their keys into two `.env`
files, then run **three terminals**: backend API, voice agent, frontend.
Follow the steps in order. Nothing here costs money on the free tiers.

## Part A — Install the tools

1. Install **Python 3.11+** from https://www.python.org/downloads
   (tick "Add python.exe to PATH" during install).
2. Install **Node.js 20+ (LTS)** from https://nodejs.org
3. Verify in a terminal:
   ```
   python --version
   node -v
   npm -v
   ```
4. Unzip `HirePilot.zip` somewhere with space, e.g. `D:\HirePilot`.
   You should see `backend`, `frontend`, `docs` folders inside.

## Part B — Create the five free accounts and collect keys

Keep a notepad open and paste each key as you get it.

### 1. MongoDB Atlas (database)
1. Go to https://www.mongodb.com/atlas → sign up → **Create** a free
   **M0** cluster (any cloud/region).
2. When asked, create a **database user** (username + password — save them).
3. **Network Access** → **Add IP Address** → **Allow Access from
   Anywhere** (`0.0.0.0/0`) for easy testing.
4. **Database** → **Connect** → **Drivers** → copy the connection string.
   It looks like:
   `mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority`
   Replace `<username>` and `<password>` with your database user.
   → This is your **MONGODB_URI**.

### 2. Clerk (login)
1. Go to https://clerk.com → sign up → **Create application**
   (name it HirePilot; enable Email sign-in).
2. Left menu → **API Keys**: copy the **Publishable key**
   (`pk_test_...`) and **Secret key** (`sk_test_...`).
3. On the same page, find your **Frontend API URL** — it looks like
   `https://your-app.clerk.accounts.dev`. That is your issuer URL.
   → Keys: **NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY**, **CLERK_SECRET_KEY**,
   **CLERK_ISSUER_URL**.

### 3. LiveKit Cloud (voice rooms)
1. Go to https://cloud.livekit.io → sign up → create a project.
2. **Settings → Keys** → create an API key. Copy the **API Key** and
   **API Secret**.
3. Your project URL is shown on the project home page:
   `wss://your-project.livekit.cloud`.
   → Keys: **LIVEKIT_URL**, **LIVEKIT_API_KEY**, **LIVEKIT_API_SECRET**.

### 4. Groq (speech-to-text + AI interviewer + scoring)
1. Go to https://console.groq.com → sign up → **API Keys** →
   **Create API Key**. Copy it (`gsk_...`).
   → Key: **GROQ_API_KEY**.

### 5. Groq Orpheus terms (text-to-speech voice)
The interviewer's voice is Groq's Orpheus model, using the same
GROQ_API_KEY. One extra step: open
https://console.groq.com/playground?model=canopylabs%2Forpheus-v1-english
and accept the model terms (click the underlined "accepted" in the
banner). Without this, TTS fails with `model_terms_required`.

## Part C — Fill in the two .env files

### Backend: copy `backend\.env.example` to `backend\.env`, then fill:
```
MONGODB_URI=<your Atlas string from B1>
MONGODB_DB_NAME=hirepilot
CLERK_SECRET_KEY=<sk_test_... from B2>
CLERK_ISSUER_URL=https://your-app.clerk.accounts.dev
FRONTEND_ORIGINS=http://localhost:3000
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=<from B3>
LIVEKIT_API_SECRET=<from B3>
GROQ_API_KEY=<gsk_... from B4>
INTERVIEWER_LLM_MODEL=openai/gpt-oss-120b
SCORING_LLM_MODEL=openai/gpt-oss-120b
```
No spaces around `=`, no quotes. If a required value is missing, the
server refuses to start and names the missing variable — that is
intentional.

### Frontend: copy `frontend\.env.local.example` to `frontend\.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=<pk_test_... from B2>
CLERK_SECRET_KEY=<sk_test_... from B2>
```

## Part D — Run the three terminals

Open the HirePilot folder in VS Code. You need **three terminals**
(Terminal → New Terminal, three times). Keep all three running.

### Terminal 1 — Backend API
```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Wait for `Application startup complete`. Check http://localhost:8000/health
in a browser — you should see `{"status":"ok",...}`.
API docs: http://localhost:8000/docs

### Terminal 2 — Voice agent
```
cd backend
.venv\Scripts\activate
python agent.py dev
```
Wait until it says it is registered / waiting for jobs. The first run
downloads the Silero voice-activity model; give it a minute.

### Terminal 3 — Frontend
```
cd frontend
npm install
npm run dev
```
Open http://localhost:3000

## Part E — Your first test interview

1. On the landing page click **I'm hiring** → sign up with your email.
2. Create your **company workspace** (any name).
3. Build an interview: title, role, 2–3 questions (add a rubric to one),
   time limit 10 minutes → **Create interview**.
4. Open the interview → in **Invite candidates**, paste a *second* email
   you can sign in with (a friend's, or your own second account) →
   **Send invites**.
5. Copy that candidate's link: `http://localhost:3000/interview/<attempt-id>`
   (shown under their email).
6. Open the link in an **incognito window**, sign up with the invited
   email, allow microphone access, click **Start interview**.
7. Talk to the interviewer. Answer each question out loud. After the
   last answer it says goodbye and the call ends.
8. Back in your recruiter window, open the candidate — you should see the
   **scorecard** (score, recommendation, strengths, growth areas,
   per-question notes) and the **full transcript**.
   If it says `score_failed`, click **Re-score**.

## Common errors

| Error | Cause | Fix |
|---|---|---|
| `Missing required environment variable: X` | `.env` incomplete | Add X to `backend\.env`, restart Terminal 1 |
| Backend hangs then Mongo timeout | Atlas IP not allowed | Atlas → Network Access → allow `0.0.0.0/0` |
| `401` on every API call | Clerk keys mismatch | Same Clerk app's keys in both `.env` files; issuer URL exact |
| Start interview → "not assigned to your email" | Signed in with a different email than invited | Sign in with the exact invited email |
| Candidate joins but silence | Agent not running | Check Terminal 2 is running `python agent.py dev` without errors |
| Agent errors about Groq | Wrong/expired API key | Re-copy keys from B4/B5 into `backend\.env`, restart Terminal 2 |
| Frontend blank / Clerk error | `.env.local` missing | Create it (Part C), restart Terminal 3 |
| Port already in use | Old server still running | Close the old terminal or change the port |

## Optional: run the tests
```
cd backend
.venv\Scripts\activate
pytest
```
All tests should pass without any real keys or database.
