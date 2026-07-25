import type { Metadata } from "next";
import Link from "next/link";
import { PrimaryNav } from "@/components/PrimaryNav";
import { AppStoreProvider } from "@/lib/store";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Era Signals",
  description: "Career and growth signal tracking from public AI viewpoints."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning>
        <AppStoreProvider>
          <header className="shell-header">
            <Link className="brand" href="/">
              AI Era Signals <span className="brand-badge">Signal Engine</span>
            </Link>
            <PrimaryNav />
          </header>
          <main>{children}</main>
        </AppStoreProvider>
      </body>
    </html>
  );
}
