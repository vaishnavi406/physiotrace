import { PatientDetail } from "@/features/trustpose/patient-detail";

export const metadata = { title: "Patient · TrustPose" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <PatientDetail patientId={(await params).id} />;
}
