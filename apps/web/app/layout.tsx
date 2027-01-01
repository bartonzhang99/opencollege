import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SiteTabBar } from "@/components/site-tab-bar";
import { AuthModal } from "@/features/auth/auth-modal";
import { AuthProvider } from "@/features/auth/auth-provider";
import { SessionEndedNotice } from "@/features/auth/session-ended-notice";
import { LanguageProvider } from "@/features/language/language-provider";
import { QueryProvider } from "@/lib/query-provider";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenCollege",
  description:
    "Verified US undergraduate and California community college transfer guidance for international students.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: { readonly children: ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-paper font-sans text-ink antialiased">
        <QueryProvider>
          <LanguageProvider>
            <AuthProvider>
              <SiteHeader />
              <SessionEndedNotice />
              <main>{children}</main>
              <SiteFooter />
              <SiteTabBar />
              <AuthModal />
            </AuthProvider>
          </LanguageProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
