// Room for a cold Render instance, which takes around 50 seconds to wake.
export const maxDuration = 180;
const BACKEND_TIMEOUT_MS = 150_000;

// Private: the schedule/v1beta trigger in vercel.json removes the public URL.
// Throwing marks the run as failed in the schedule's execution history.
export async function POST(request: Request): Promise<Response> {
  const apiBase = process.env.NEXT_PUBLIC_API_BASE;
  const token = process.env.KEEP_ALIVE_TOKEN;
  if (!apiBase || !token) {
    throw new Error("NEXT_PUBLIC_API_BASE and KEEP_ALIVE_TOKEN must both be set");
  }

  const started = Date.now();
  const response = await fetch(`${apiBase}/keep-alive`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
    signal: AbortSignal.timeout(BACKEND_TIMEOUT_MS),
  });
  if (!response.ok) {
    throw new Error(`keep-alive backend returned ${response.status}`);
  }
  console.info(`keep-alive run ${request.headers.get("ce-id")} ok in ${Date.now() - started} ms`);
  return Response.json({ status: "ok" });
}
