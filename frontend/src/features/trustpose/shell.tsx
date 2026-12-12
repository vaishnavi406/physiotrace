import Link from "next/link";
import { Brand } from "@/features/ui/icons";
import type { Profile } from "./types";

// Header for signed-in pages: brand, who is signed in, and sign out.
export function Shell({ profile, children }: { profile: Profile; children: React.ReactNode }) {
  const home = profile.role === "patient" ? "/patient" : "/clinician";
  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <header className="topbar">
        <Link href={home} className="brand-link" aria-label="TrustPose home">
          <Brand />
        </Link>
        <div className="topbar-user">
          <span>
            {profile.display_name}
            <small>{profile.role === "patient" ? "Patient" : "Clinician"}</small>
          </span>
          <form action="/logout" method="post">
            <button className="button-quiet" type="submit">Sign out</button>
          </form>
        </div>
      </header>
      <main id="main" className="page">{children}</main>
    </>
  );
}
