"use client";

import type { CSSProperties } from "react";

function tier(score: number | null | undefined): "good" | "warn" | "bad" | "unknown" {
  if (score == null) return "unknown";
  if (score > 80) return "good";
  if (score >= 60) return "warn";
  return "bad";
}

const styles: Record<string, CSSProperties> = {
  good: { background: "#14532d", color: "#bbf7d0" },
  warn: { background: "#713f12", color: "#fde68a" },
  bad: { background: "#7f1d1d", color: "#fecaca" },
  unknown: { background: "#374151", color: "#e5e7eb" },
};

export function ScoreBadge({ score }: { score: number | null | undefined }) {
  const t = tier(score);
  const label = score == null ? "Unknown" : `${score}`;
  return (
    <span
      style={{
        ...styles[t],
        padding: "2px 10px",
        borderRadius: 999,
        fontSize: 12,
        fontWeight: 600,
      }}
    >
      {label}
    </span>
  );
}
