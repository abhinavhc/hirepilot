"use client";

// Candidate interview page.
// 1. Shows public landing info (company, role, duration) before sign-in.
// 2. After sign-in, "Start interview" calls the backend start gate,
//    which returns a LiveKit token scoped to this attempt's room.
// 3. The voice room connects: the AI interviewer agent joins the same
//    room and the spoken conversation begins.
import {
  BarVisualizer,
  DisconnectButton,
  LiveKitRoom,
  RoomAudioRenderer,
  useLocalParticipant,
  useVoiceAssistant,
} from "@livekit/components-react";
import { SignInButton, Show } from "@clerk/nextjs";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, fetchPublicInfo, useApi } from "@/lib/api";
import type { PublicInfo, StartResponse } from "@/lib/types";

function VoiceRoom() {
  const { state, audioTrack } = useVoiceAssistant();
  const { localParticipant } = useLocalParticipant();
  const [micOn, setMicOn] = useState(true);

  async function toggleMic() {
    const next = !micOn;
    await localParticipant.setMicrophoneEnabled(next);
    setMicOn(next);
  }

  return (
    <div className="flex flex-col items-center gap-6 py-10">
      <div className="h-32 w-full max-w-md">
        <BarVisualizer state={state} trackRef={audioTrack} barCount={24} />
      </div>
      <p className="text-sm capitalize text-slate-600">
        Interviewer is {state === "speaking" ? "speaking" : state}…
      </p>
      <div className="flex gap-3">
        <button
          onClick={toggleMic}
          className="rounded-md border bg-white px-5 py-2 font-medium"
        >
          {micOn ? "Mute microphone" : "Unmute microphone"}
        </button>
        <DisconnectButton className="rounded-md bg-red-600 px-5 py-2 font-medium text-white">
          End interview
        </DisconnectButton>
      </div>
      <RoomAudioRenderer />
    </div>
  );
}

export default function InterviewPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const api = useApi();
  const [info, setInfo] = useState<PublicInfo | null>(null);
  const [connection, setConnection] = useState<StartResponse | null>(null);
  const [ended, setEnded] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchPublicInfo(attemptId)
      .then(setInfo)
      .catch((e) => setError(e instanceof Error ? e.message : "Interview not found"));
  }, [attemptId]);

  async function onStart() {
    setError("");
    try {
      setConnection(await api.startAttempt(attemptId));
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        setError(
          "This interview is not assigned to your signed-in email. Sign in with the exact email the recruiter invited.",
        );
      } else if (e instanceof ApiError && e.status === 409) {
        setError("This interview has already been started or finished.");
      } else if (e instanceof ApiError && e.status === 410) {
        setError("This interview link has expired.");
      } else {
        setError(e instanceof Error ? e.message : "Could not start the interview");
      }
    }
  }

  if (connection && !ended) {
    return (
      <LiveKitRoom
        token={connection.token}
        serverUrl={connection.url}
        connect
        audio
        video={false}
        onDisconnected={() => setEnded(true)}
      >
        <VoiceRoom />
      </LiveKitRoom>
    );
  }

  if (ended) {
    return (
      <section className="py-16 text-center">
        <h1 className="text-2xl font-bold">Interview complete</h1>
        <p className="mt-2 text-slate-600">
          Thank you for your time. The recruiting team will review your
          interview and get back to you.
        </p>
      </section>
    );
  }

  return (
    <section className="mx-auto max-w-lg rounded-lg border bg-white p-8 text-center">
      {info ? (
        <>
          <p className="text-sm uppercase tracking-wide text-slate-500">
            {info.company_name}
          </p>
          <h1 className="mt-1 text-2xl font-bold">{info.interview_title}</h1>
          <p className="mt-2 text-slate-600">
            {info.role} · {info.question_count} question(s) · about{" "}
            {info.time_limit_minutes} minutes
          </p>
          <p className="mt-4 text-sm text-slate-600">
            You will have a spoken conversation with our AI interviewer.
            Please use headphones and sit somewhere quiet. The interview can
            only be started once.
          </p>
        </>
      ) : (
        <p>Loading interview…</p>
      )}
      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
      <div className="mt-6">
        <Show when="signed-out">
          <SignInButton mode="modal">
            <button className="rounded-md bg-slate-900 px-6 py-2.5 font-medium text-white">
              Sign in to start
            </button>
          </SignInButton>
        </Show>
        <Show when="signed-in">
          <button
            onClick={onStart}
            className="rounded-md bg-slate-900 px-6 py-2.5 font-medium text-white"
          >
            Start interview
          </button>
        </Show>
      </div>
    </section>
  );
}
