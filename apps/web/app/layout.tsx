import {OfflineSupport} from "../components/OfflineSupport";
import palette from "../../../packages/api-client/src/palette.json";
import "@fontsource-variable/noto-sans";
import "@fontsource-variable/noto-sans-devanagari";
import "@fontsource-variable/noto-sans-telugu";
import "@fontsource-variable/noto-sans-tamil";
import "@fontsource-variable/noto-sans-kannada";
import "@fontsource-variable/noto-sans-malayalam";
import type { Metadata, Viewport } from "next";
import { Toaster } from "sonner";
import "./globals.css";


export const metadata: Metadata = {
  manifest:"/manifest.json",
  title: {
    default: "Public GrievanceGrid",
    template: "%s | Public GrievanceGrid",
  },
  description: "Public civic grievance reporting and city resolution infrastructure.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <style>{":root{"+Object.entries(palette).map(([name,value])=>"--gg-"+name+":"+value+";").join("")+"}"}</style>
        <meta name="color-scheme" content="light" />
      </head>
      <body>
        {process.env.NEXT_PUBLIC_DISPOSABLE_DEMO === "1" && (
          <aside className="demo-notice" role="note">
            Academic demonstration · Use fictional details and a unique test password. Accounts, reports and
            photos can disappear after inactivity. Email delivery is off.
          </aside>
        )}
        {children}
        <OfflineSupport/>
        <Toaster position="top-right" />
      </body>
    </html>
  );
}
