"use client";

import { useCallback, useMemo } from "react";
import { apiFetch } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

// Calls /physio on the TrustPose API with the signed-in user's access token.
export function useApi() {
  const supabase = useMemo(() => createClient(), []);
  return useCallback(
    async <T = unknown>(path: string, method = "GET", body?: object): Promise<T> => {
      const { data } = await supabase.auth.getSession();
      const token = data.session?.access_token;
      if (!token) throw new Error("Your session has ended. Sign in again.");
      return apiFetch("/physio" + path, token, {
        method,
        ...(body
          ? { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }
          : {}),
      });
    },
    [supabase],
  );
}
