import { PatientReport } from "@/features/trustpose/patient-report";

export const metadata = { title: "Report · TrustPose" };

const DAY = /^\d{4}-\d{2}-\d{2}$/;

// Defaults to the last 30 days (UTC) when the range is missing or malformed.
export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ start?: string; end?: string }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const today = new Date();
  const end = query.end && DAY.test(query.end) ? query.end : today.toISOString().slice(0, 10);
  const start =
    query.start && DAY.test(query.start)
      ? query.start
      : new Date(Date.parse(end + "T12:00:00Z") - 29 * 86400000).toISOString().slice(0, 10);
  return <PatientReport patientId={id} start={start} end={end} />;
}
