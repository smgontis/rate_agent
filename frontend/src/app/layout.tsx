import type { Metadata } from "next";
import { Yantramanav, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import "@copilotkit/react-core/v2/styles.css";

const yantramanav = Yantramanav({
  subsets: ["latin"],
  weight: ["100", "300", "400", "500", "700"],
  variable: "--font-yantramanav",
  display: "swap",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Rate Extraction Agent",
  description: "Insurance rate extraction with generative AI",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${yantramanav.variable} ${jetbrains.variable}`}>
      <body>{children}</body>
    </html>
  );
}
