import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: "OfferShield — Don't Trust the Offer. Verify the Opportunity.",
  description: 'OfferShield helps students, job seekers, and freelancers review suspicious employment offers with transparent, evidence-based risk assessments.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;1,9..40,400&family=IBM+Plex+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap" rel="stylesheet" />
      </head>
      <body className="bg-[#080B14] text-[#F4F7FF] antialiased selection:bg-[#62D8FF]/20 selection:text-[#F4F7FF]">{children}</body>
    </html>
  );
}
