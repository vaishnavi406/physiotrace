import type { Viewport } from "next";
import "./globals.css";

export const metadata = {
  title: "TrustPose · Rehab measurements you can trust.",
  description: "Rehab measurements you can trust. Range of motion from your webcam, with every rep marked Trusted or Unclear.",
};

export const viewport: Viewport = { themeColor: "#ffffff" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
