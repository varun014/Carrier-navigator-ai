import type { PipelineEvent, QuestionnaireAnswers, Submission } from "../types";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8003";
const TOKEN_KEY = "career_navigator_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // response body wasn't JSON -- fall back to statusText
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export function signup(email: string, password: string) {
  return request<{ access_token: string }>("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function login(email: string, password: string) {
  return request<{ access_token: string }>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function listSubmissions() {
  return request<Submission[]>("/api/career/submissions");
}

export function getSubmission(id: string) {
  return request<Submission>(`/api/career/submissions/${id}`);
}

/**
 * Streams the three-agent pipeline via Server-Sent Events framed over a
 * plain POST response body. We can't use the browser's EventSource here
 * because it only supports GET requests and can't attach an Authorization
 * header -- so instead we read the fetch response body manually and parse
 * "event: ...\ndata: ...\n\n" frames ourselves.
 */
export async function streamAnalyze(
  payload: {
    answers: QuestionnaireAnswers;
    feedback?: string;
    parent_submission_id?: string;
  },
  onEvent: (event: PipelineEvent) => void
): Promise<void> {
  const token = getToken();
  const res = await fetch(`${API_URL}/api/career/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok || !res.body) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      const dataLine = frame
        .split("\n")
        .find((line) => line.startsWith("data: "));
      if (!dataLine) continue;
      const json = dataLine.slice("data: ".length);
      try {
        const parsed = JSON.parse(json) as PipelineEvent;
        onEvent(parsed);
      } catch {
        // malformed frame -- skip rather than crash the whole stream
      }
    }
  }
}

export { ApiError };
