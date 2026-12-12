"use server";

import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { configured } from "@/features/trustpose/profile";

const back = (mode: "signin" | "signup", message: string) =>
  redirect(`/?mode=${mode}&error=${encodeURIComponent(message)}`);

export async function signIn(form: FormData) {
  if (!configured()) back("signin", "Fill in the Supabase values in .env first.");
  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword({
    email: String(form.get("email") ?? "").trim(),
    password: String(form.get("password") ?? ""),
  });
  if (error) back("signin", error.message);
  redirect("/");
}

export async function signUp(form: FormData) {
  if (!configured()) back("signup", "Fill in the Supabase values in .env first.");
  const role = form.get("role");
  if (role !== "patient" && role !== "clinician") back("signup", "Choose Patient or Clinician.");
  // The database refuses an account without this consent too.
  if (form.get("consent") !== "yes") back("signup", "Tick the consent box to create an account.");
  const supabase = await createClient();
  const { data, error } = await supabase.auth.signUp({
    email: String(form.get("email") ?? "").trim(),
    password: String(form.get("password") ?? ""),
    options: {
      data: {
        display_name: String(form.get("display_name") ?? "").trim().slice(0, 100),
        role,
        consent: "true",
      },
    },
  });
  if (error) back("signup", error.message);
  // No session means "Confirm email" is still on in the Supabase dashboard.
  if (!data.session)
    back("signin", "Account created, but Supabase asks for email confirmation. Turn off Confirm email in the dashboard.");
  redirect("/");
}
