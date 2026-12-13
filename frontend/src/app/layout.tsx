import type { Metadata } from "next";
import { Archivo, Courier_Prime, Noto_Sans_Devanagari } from "next/font/google";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  axes: ["wdth"],
  variable: "--font-archivo",
});

const courier = Courier_Prime({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-courier",
});

// Hindi drafts and Hindi offers: one Devanagari face everywhere instead of whatever the device has.
const devanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "600", "700"],
  variable: "--font-devanagari",
});

export const metadata: Metadata = {
  title: "ScamShield: check a job offer before you pay",
  description: "Paste an internship or job offer and see which lines look like a scam, and what to do next.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${archivo.variable} ${courier.variable} ${devanagari.variable}`}>
      <body>{children}</body>
    </html>
  );
}
