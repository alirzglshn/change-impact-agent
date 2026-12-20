export interface User {
  id: string;
  username: string;
  role: "member" | "viewer";
}

export type JobState = "queued" | "running" | "succeeded" | "failed";

export interface Job {
  id: string;
  state: JobState;
  progress: number;
  attempts: number;
  result_digest: string | null;
  error_code: string | null;
  created_at: string;
}

export interface JobEvent {
  sequence: number;
  state: JobState;
  progress: number;
  attempt: number;
  result_digest: string | null;
  error_code: string | null;
}

export class RequestError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/v1" + path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new RequestError(
      response.status,
      body?.error?.message ?? "The request failed.",
    );
  }
  return response.status === 204 ? (undefined as T) : await response.json();
}

function postCredentials(path: string, username: string, password: string) {
  return call(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
}

export const api = {
  me: () => call<User>("/auth/me"),
  register: (username: string, password: string) =>
    postCredentials("/auth/register", username, password),
  login: (username: string, password: string) =>
    postCredentials("/auth/login", username, password),
  logout: () => call<void>("/auth/logout", { method: "POST" }),
  jobs: () => call<Job[]>("/jobs"),
  job: (id: string) => call<Job>("/jobs/" + encodeURIComponent(id)),
  start: (key: string) =>
    call<Job>("/jobs/demo", {
      method: "POST",
      headers: { "Idempotency-Key": key },
    }),
  events: (id: string) =>
    new EventSource("/api/v1/jobs/" + encodeURIComponent(id) + "/events"),
};

export function message(error: unknown) {
  return error instanceof Error ? error.message : "The request failed.";
}
