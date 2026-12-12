import { SessionScreen } from "@/features/trustpose/session-screen";

export const metadata = { title: "Session · TrustPose" };

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  return <SessionScreen sessionId={(await params).sessionId} />;
}
