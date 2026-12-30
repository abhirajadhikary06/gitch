import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "sonner";

export const metadata: Metadata = {
  title: "Gitch — Your contributions. Your colors. Your style.",
  description:
    "Transform your GitHub contribution graph into beautiful, personalized heatmaps. Export SVG, PNG, and embed in your README.",
  openGraph: {
    title: "Gitch",
    description: "Custom GitHub contribution heatmap studio",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">
        {children}
        <Toaster theme="dark" position="bottom-right" richColors />
      </body>
    </html>
  );
}
