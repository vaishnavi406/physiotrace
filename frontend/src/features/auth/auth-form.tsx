import Link from "next/link";
import { Brand } from "@/features/ui/icons";
import { signIn, signUp } from "./actions";

export const CONSENT_TEXT =
  "I agree that my exercise measurements (not video) are stored and shared with my clinician.";

// One page for both: sign in, or create an account with a role and consent.
export function AuthForm({ mode, error }: { mode: "signin" | "signup"; error?: string }) {
  const signup = mode === "signup";
  return (
    <main id="main" className="auth">
      <div className="auth-card">
        <Brand />
        <p className="tagline">Rehab measurements you can trust.</p>
        <h1>{signup ? "Create your account" : "Sign in"}</h1>
        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}
        <form action={signup ? signUp : signIn} className="form">
          {signup && (
            <div className="field">
              <label htmlFor="display_name">Your name</label>
              <input id="display_name" name="display_name" autoComplete="name" maxLength={100} required />
            </div>
          )}
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" name="email" type="email" autoComplete="email" required />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              name="password"
              type="password"
              minLength={8}
              autoComplete={signup ? "new-password" : "current-password"}
              aria-describedby={signup ? "password-hint" : undefined}
              required
            />
            {signup && <small id="password-hint">At least 8 characters.</small>}
          </div>
          {signup && (
            <>
              <fieldset className="field roles">
                <legend>I am a</legend>
                <label className="choice">
                  <input type="radio" name="role" value="patient" defaultChecked required /> Patient
                </label>
                <label className="choice">
                  <input type="radio" name="role" value="clinician" /> Clinician
                </label>
              </fieldset>
              <label className="choice consent">
                <input type="checkbox" name="consent" value="yes" required /> {CONSENT_TEXT}
              </label>
            </>
          )}
          <button className="button-primary" type="submit">
            {signup ? "Create account" : "Sign in"}
          </button>
        </form>
        <p className="auth-switch">
          {signup ? "Already have an account? " : "New to TrustPose? "}
          <Link href={signup ? "/" : "/?mode=signup"}>{signup ? "Sign in" : "Create an account"}</Link>
        </p>
      </div>
    </main>
  );
}
