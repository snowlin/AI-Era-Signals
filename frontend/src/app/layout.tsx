import type { Metadata } from "next";
import { Fraunces } from "next/font/google";
import Link from "next/link";
import { PrimaryNav } from "@/components/PrimaryNav";
import { UserNav } from "@/components/UserNav";
import { Footer } from "@/components/Footer";
import { AppStoreProvider } from "@/lib/store";
import "./globals.css";

const displaySerif = Fraunces({
  subsets: ["latin"],
  weight: ["400", "600", "900"],
  style: ["normal", "italic"],
  variable: "--font-display",
  display: "swap"
});

export const metadata: Metadata = {
  title: "AI Era Signals",
  description: "Career and growth signal tracking from public AI viewpoints."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={displaySerif.variable}>
      <body suppressHydrationWarning>
        <AppStoreProvider>
          <header className="shell-header">
            <Link className="brand" href="/">
              AI Era Signals
            </Link>
            <PrimaryNav />
            <UserNav />
          </header>
          <main>{children}</main>
          <Footer />
        </AppStoreProvider>
      </body>
    </html>
  );
}
