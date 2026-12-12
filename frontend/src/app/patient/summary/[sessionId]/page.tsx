import { SessionSummaryPage } from "@/features/trustpose/session-summary";

export const metadata = { title: "Summary · TrustPose" };

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  return <SessionSummaryPage sessionId={(await params).sessionId} />;
}
