# Container image for the voice agent worker only.
# The API itself can run anywhere Python runs (Render, Railway, a VM...).
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-download the Silero VAD model so the first interview is not slow
RUN python -c "from livekit.plugins import silero; silero.VAD.load()" || true

CMD ["python", "agent.py", "start"]
