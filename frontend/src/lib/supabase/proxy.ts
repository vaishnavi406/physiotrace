import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

const PROTECTED = ["/patient", "/clinician"];

// Refreshes the session cookie on every request and sends signed-out visitors
// to the sign-in page. Redirects use request.url so they stay on the same host.
export async function updateSession(request: NextRequest) {
  let response = NextResponse.next({ request });
  const guarded = PROTECTED.some((p) => request.nextUrl.pathname.startsWith(p));
  if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY) {
    return guarded
      ? NextResponse.redirect(new URL("/?error=Fill%20in%20the%20Supabase%20values%20in%20.env%20first", request.url))
      : response;
  }
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL,
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
    {
      cookies: {
        getAll: () => request.cookies.getAll(),
        setAll(list) {
          list.forEach(({ name, value }) => request.cookies.set(name, value));
          response = NextResponse.next({ request });
          list.forEach(({ name, value, options }) => response.cookies.set(name, value, options));
        },
      },
    },
  );
  const { data } = await supabase.auth.getClaims();
  if (!data?.claims && guarded) {
    const redirect = NextResponse.redirect(new URL("/", request.url));
    // Keep any cookies the refresh just set.
    response.cookies.getAll().forEach((c) => redirect.cookies.set(c));
    return redirect;
  }
  return response;
}
