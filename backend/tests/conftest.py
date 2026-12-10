"""Set dummy environment variables BEFORE any app module is imported,
so settings validation passes in tests without real API keys."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

for key, value in {
    "MONGODB_URI": "mongodb://127.0.0.1:27017",
    "CLERK_SECRET_KEY": "sk_test_dummy",
    "CLERK_ISSUER_URL": "https://example.clerk.accounts.dev",
    "LIVEKIT_URL": "wss://example.livekit.cloud",
    "LIVEKIT_API_KEY": "dummy",
    "LIVEKIT_API_SECRET": "dummy",
    "GROQ_API_KEY": "gsk_dummy",
    "DEEPGRAM_API_KEY": "dummy",
}.items():
    os.environ.setdefault(key, value)
