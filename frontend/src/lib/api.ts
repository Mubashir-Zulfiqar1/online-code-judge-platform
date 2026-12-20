import { DEMO_PROBLEMS, DEMO_QUEUE, DEMO_SUBMISSIONS, DEMO_USERS, Language, Problem, Role, Submission, User } from "./demo";

export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const TOKEN_KEY = "ocj_token";
const USER_KEY = "ocj_user";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}
export function getStoredUser(): User | null {
  if (typeof window === "undefined") return null;
  try { const raw = window.localStorage.getItem(USER_KEY); return raw ? (JSON.parse(raw) as User) : null; }
  catch { return null; }
}
export function storeAuth(token: string, user: User) {
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  window.dispatchEvent(new Event("ocj-auth"));
}
export function clearAuth() {
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new Event("ocj-auth"));
}

export interface Result<T> { data: T; demo: boolean; }

/** Fetch with JWT + timeout. Throws on network/HTTP error so callers can fall back to demo data. */
async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4500);
  try {
    const token = getToken();
    const res = await fetch(`${API_URL}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(token && token !== "demo-token" ? { Authorization: `Bearer ${token}` } : {}),
        ...(init.headers || {}),
      },
    });
    if (!res.ok) throw new Error(`API ${res.status}`);
    return (await res.json()) as T;
  } finally { clearTimeout(timer); }
}

async function withFallback<T>(fn: () => Promise<T>, fallback: T): Promise<Result<T>> {
  try { return { data: await fn(), demo: false }; }
  catch { return { data: fallback, demo: true }; }
}

export async function login(email: string, password: string, role: Role = "student"): Promise<Result<User>> {
  return withFallback(async () => {
    const data = await request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST", body: JSON.stringify({ email, password }),
    });
    storeAuth(data.access_token, data.user);
    return data.user;
  }, (() => {
    const user: User = { id: 1, name: role === "admin" ? "Demo Admin" : role === "teacher" ? "Demo Teacher" : "Demo Student", email, role };
    storeAuth("demo-token", user);
    return user;
  })());
}

export async function register(name: string, email: string, password: string): Promise<Result<User>> {
  return withFallback(async () => {
    const data = await request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST", body: JSON.stringify({ name, email, password }),
    });
    storeAuth(data.access_token, data.user);
    return data.user;
  }, (() => {
    const user: User = { id: 1, name, email, role: "student" };
    storeAuth("demo-token", user);
    return user;
  })());
}

export const getProblems = () => withFallback(() => request<Problem[]>("/problems"), DEMO_PROBLEMS);
export const getProblem = (id: number) =>
  withFallback(() => request<Problem>(`/problems/${id}`), DEMO_PROBLEMS.find((p) => p.id === id) || DEMO_PROBLEMS[0]);
export const getSubmissions = () => withFallback(() => request<Submission[]>("/submissions/me"), DEMO_SUBMISSIONS);
export const getAllSubmissions = () => withFallback(() => request<Submission[]>("/submissions"), DEMO_SUBMISSIONS);
export const getUsers = () => withFallback(() => request<typeof DEMO_USERS>("/admin/users"), DEMO_USERS);
export const getQueue = () => withFallback(() => request<typeof DEMO_QUEUE>("/admin/queue"), DEMO_QUEUE);

export interface TestResult { name: string; passed: boolean; input: string; expected: string; actual: string; runtimeMs: number; }
export interface JudgeResult { verdict: string; score: number; runtimeMs: number; memoryKb: number; tests: TestResult[]; message?: string; }

function demoJudge(problem: Problem, code: string, hidden: boolean): JudgeResult {
  const looksEmpty = code.trim().length < 30 || code.includes("TODO: write your solution");
  const tests = problem.examples.map((ex, i) => ({
    name: hidden ? `Hidden test ${i + 1}` : `Public test ${i + 1}`,
    passed: !looksEmpty, input: ex.input, expected: ex.output,
    actual: looksEmpty ? "(no output — starter code)" : ex.output, runtimeMs: 12 + i * 7,
  }));
  const passed = tests.filter((t) => t.passed).length;
  return {
    verdict: looksEmpty ? "Wrong Answer" : "Accepted",
    score: tests.length ? Math.round((passed / tests.length) * 100) : 0,
    runtimeMs: 42, memoryKb: 14336, tests,
    message: "Demo mode: backend unreachable, so this verdict is simulated locally and is not a real judge result.",
  };
}

export async function runCode(problem: Problem, language: Language, code: string): Promise<Result<JudgeResult>> {
  return withFallback(
    () => request<JudgeResult>(`/problems/${problem.id}/run`, { method: "POST", body: JSON.stringify({ language, code }) }),
    demoJudge(problem, code, false),
  );
}
export async function submitCode(problem: Problem, language: Language, code: string): Promise<Result<JudgeResult>> {
  return withFallback(
    () => request<JudgeResult>(`/problems/${problem.id}/submit`, { method: "POST", body: JSON.stringify({ language, code }) }),
    demoJudge(problem, code, true),
  );
}
export async function createProblem(payload: Record<string, unknown>): Promise<Result<{ id: number }>> {
  return withFallback(
    () => request<{ id: number }>("/problems", { method: "POST", body: JSON.stringify(payload) }),
    { id: DEMO_PROBLEMS.length + 1 },
  );
}
