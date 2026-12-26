import "../../../packages/tokens/portal.css";
import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { Toaster } from "sonner";
import "./globals.css";
import "./civic.css";

const sans = localFont({
  src: "./fonts/source-sans-3.woff2",
  weight: "200 900",
  variable: "--font-inter",
});
const serif = localFont({
  src: "./fonts/source-serif-4.woff2",
  weight: "200 900",
  variable: "--serif",
});

export const metadata: Metadata = {
  title: {
    default: "Public GrievanceGrid",
    template: "%s | Public GrievanceGrid",
  },
  description:
    "Public civic grievance reporting and city resolution infrastructure.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${sans.variable} ${serif.variable}`}
      suppressHydrationWarning
    >
      <head>
        <meta name="color-scheme" content="light" />
      </head>
      <body>
        {children}
        <Toaster position="top-right" />
      </body>
    </html>
  );
}
