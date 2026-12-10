// Typed API client. Every authenticated call attaches the Clerk session
// token as `Authorization: Bearer <token>`; the backend verifies it.
"use client";

import { useAuth } from "@clerk/nextjs";
import { useCallback } from "react";
import type {
  Attempt,
  Company,
  Interview,
  PublicInfo,
  Question,
  StartResponse,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function parseError(res: Response): Promise<never> {
  let message = `Request failed (${res.status})`;
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") message = data.detail;
    else if (Array.isArray(data?.detail)) message = data.detail[0]?.msg ?? message;
  } catch {
    /* keep default message */
  }
  throw new ApiError(res.status, message);
}

export function useApi() {
  const { getToken } = useAuth();

  const request = useCallback(
    async <T>(path: string, options: RequestInit = {}): Promise<T> => {
      const token = await getToken();
      const res = await fetch(`${API_URL}${path}`, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...(options.headers ?? {}),
        },
      });
      if (!res.ok) return parseError(res);
      return res.json() as Promise<T>;
    },
    [getToken],
  );

  return {
    me: () =>
      request<{ clerk_id: string; emails: string[]; company: Company | null }>("/api/me"),
    createCompany: (name: string) =>
      request<Company>("/api/companies", {
        method: "POST",
        body: JSON.stringify({ name }),
      }),
    listInterviews: () => request<Interview[]>("/api/interviews"),
    createInterview: (payload: {
      title: string;
      role: string;
      questions: Question[];
      time_limit_minutes: number;
      expires_at?: string | null;
    }) =>
      request<Interview>("/api/interviews", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    getInterview: (id: string) => request<Interview>(`/api/interviews/${id}`),
    invite: (interviewId: string, emails: string[]) =>
      request<{ invited: Attempt[]; skipped_duplicates: string[] }>(
        `/api/interviews/${interviewId}/invites`,
        { method: "POST", body: JSON.stringify({ emails }) },
      ),
    deleteInterview: (id: string) =>
      request<{ deleted: boolean }>(`/api/interviews/${id}`, { method: "DELETE" }),
    getAttempt: (id: string) => request<Attempt>(`/api/attempts/${id}`),
    rescoreAttempt: (id: string) =>
      request<Attempt>(`/api/attempts/${id}/rescore`, { method: "POST" }),
    resetAttempt: (id: string) =>
      request<Attempt>(`/api/attempts/${id}/reset`, { method: "POST" }),
    deleteAttempt: (id: string) =>
      request<{ deleted: boolean }>(`/api/attempts/${id}`, { method: "DELETE" }),
    myAttempts: () => request<Attempt[]>("/api/my-attempts"),
    startAttempt: (id: string) =>
      request<StartResponse>(`/api/attempts/${id}/start`, { method: "POST" }),
  };
}

/** Public endpoint — no token needed (interview landing page). */
export async function fetchPublicInfo(attemptId: string): Promise<PublicInfo> {
  const res = await fetch(`${API_URL}/api/attempts/${attemptId}/public-info`);
  if (!res.ok) return parseError(res);
  return res.json() as Promise<PublicInfo>;
}
