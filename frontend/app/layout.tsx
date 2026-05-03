import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "voltrun",
  description: "Traceable post-training",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header
          style={{
            background: "#111827",
            color: "#f9fafb",
            padding: "12px 20px",
            display: "flex",
            gap: 20,
            alignItems: "center",
            flexWrap: "wrap",
          }}
        >
          <strong>voltrun</strong>
          <nav style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            <a href="/" style={{ color: "#e5e7eb" }}>
              Home
            </a>
            <a href="/datasets" style={{ color: "#e5e7eb" }}>
              Datasets
            </a>
            <a href="/runs" style={{ color: "#e5e7eb" }}>
              Runs
            </a>
            <a href="/lineage" style={{ color: "#e5e7eb" }}>
              Lineage
            </a>
            <a href="/dashboard" style={{ color: "#e5e7eb" }}>
              Dashboard
            </a>
          </nav>
        </header>
        <main style={{ maxWidth: 1100, margin: "24px auto", padding: "0 16px" }}>{children}</main>
      </body>
    </html>
  );
}
