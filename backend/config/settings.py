"""Central settings. Loaded once at import time.

Fail-fast rule: if a required environment variable is missing, the app
refuses to start and prints exactly which variable is missing. This is
much easier to debug than a mysterious error halfway through a request.
"""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()  # reads backend/.env when running locally


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Copy backend/.env.example to backend/.env and fill it in."
        )
    return value


@dataclass
class Settings:
    # Database
    mongodb_uri: str = field(default_factory=lambda: _required("MONGODB_URI"))
    mongodb_db_name: str = field(default_factory=lambda: os.getenv("MONGODB_DB_NAME", "hirepilot"))

    # Clerk (authentication). The issuer URL looks like
    # https://your-app.clerk.accounts.dev and is used to fetch the public
    # keys that verify session tokens.
    clerk_secret_key: str = field(default_factory=lambda: _required("CLERK_SECRET_KEY"))
    clerk_issuer_url: str = field(default_factory=lambda: _required("CLERK_ISSUER_URL").rstrip("/"))

    # CORS: comma-separated list of frontend origins allowed to call the API
    frontend_origins: list = field(
        default_factory=lambda: [
            o.strip() for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:3000").split(",") if o.strip()
        ]
    )

    # LiveKit (real-time voice rooms)
    livekit_url: str = field(default_factory=lambda: _required("LIVEKIT_URL"))
    livekit_api_key: str = field(default_factory=lambda: _required("LIVEKIT_API_KEY"))
    livekit_api_secret: str = field(default_factory=lambda: _required("LIVEKIT_API_SECRET"))

    # AI providers
    groq_api_key: str = field(default_factory=lambda: _required("GROQ_API_KEY"))
    deepgram_api_key: str = field(default_factory=lambda: os.getenv("DEEPGRAM_API_KEY", ""))  # unused; TTS is Groq Orpheus
    interviewer_llm_model: str = field(
        default_factory=lambda: os.getenv("INTERVIEWER_LLM_MODEL", "openai/gpt-oss-120b")
    )
    scoring_llm_model: str = field(
        default_factory=lambda: os.getenv("SCORING_LLM_MODEL", "openai/gpt-oss-120b")
    )


settings = Settings()
