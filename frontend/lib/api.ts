export const browserApiBase =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Server-side (Docker): prefer service hostname; browser: same as public URL. */
export function serverApiBase(): string {
  return process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
}

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const base = typeof window === "undefined" ? serverApiBase() : browserApiBase;
  const r = await fetch(`${base}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(t || r.statusText);
  }
  return r.json() as Promise<T>;
}
