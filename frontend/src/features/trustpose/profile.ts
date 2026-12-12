import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import type { Profile, Role } from "./types";

export const configured = () =>
  Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY);

// The signed-in person's profile, or null when nobody is signed in.
export async function currentProfile(): Promise<Profile | null> {
  if (!configured()) return null;
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) return null;
  const { data: profile } = await supabase
    .from("care_profiles")
    .select("id,display_name,email,role")
    .eq("id", data.user.id)
    .maybeSingle();
  return (profile as Profile | null) ?? null;
}

export const homeFor = (role: Role) => (role === "patient" ? "/patient" : "/clinician");

// Pages for one role: anyone else goes to their own home, or to sign-in.
export async function requireRole(role: Role): Promise<Profile> {
  const profile = await currentProfile();
  if (!profile) redirect("/");
  if (profile.role !== role) redirect(homeFor(profile.role));
  return profile;
}
