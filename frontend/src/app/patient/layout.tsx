import { Shell } from "@/features/trustpose/shell";

// Checked on every request: who is signed in decides what is shown.
export const dynamic = "force-dynamic";
import { requireRole } from "@/features/trustpose/profile";

export default async function PatientLayout({ children }: { children: React.ReactNode }) {
  return <Shell profile={await requireRole("patient")}>{children}</Shell>;
}
