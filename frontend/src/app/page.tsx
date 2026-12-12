import { redirect } from "next/navigation";
import { AuthForm } from "@/features/auth/auth-form";
import { currentProfile, homeFor } from "@/features/trustpose/profile";

export default async function SignInPage({
  searchParams,
}: {
  searchParams: Promise<{ error?: string; mode?: string }>;
}) {
  const profile = await currentProfile();
  if (profile) redirect(homeFor(profile.role));
  const { error, mode } = await searchParams;
  return <AuthForm mode={mode === "signup" ? "signup" : "signin"} error={error} />;
}
