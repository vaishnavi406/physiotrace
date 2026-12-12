// Calls the FastAPI backend with the user's Supabase access token. Every call
// has a timeout, so a stopped API shows an error instead of loading forever.
export async function apiFetch(path: string, token: string, init: RequestInit = {}) {
  let res: Response;
  try {
    res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}${path}`, {
      ...init,
      cache: "no-store",
      signal: init.signal ?? AbortSignal.timeout(20_000),
      headers: { ...init.headers, Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError")
      throw new Error("The TrustPose API did not respond. Check that the backend is running, then retry.");
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new Error(`Could not reach the TrustPose API at ${process.env.NEXT_PUBLIC_API_URL}. Start the backend, then retry.`);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : body.detail?.[0]?.msg;
    throw new Error(detail ?? `API returned ${res.status}`);
  }
  return res.status === 204 ? null : res.json();
}
