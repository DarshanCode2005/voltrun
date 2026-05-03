"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { fetchJson } from "@/lib/api";

type Sample = {
  idx: number;
  prompt: string;
  response: string;
  source: string;
  metadata: Record<string, unknown>;
  content_hash: string;
};

type ModifiedEntry = {
  idx: number;
  before: Sample;
  after: Sample;
};

type Diff = {
  dataset_id: number;
  from_version: number;
  to_version: number;
  added: Sample[];
  removed: Sample[];
  modified: ModifiedEntry[];
  summary: Record<string, number>;
};

const cardBase: React.CSSProperties = {
  border: "1px solid #e5e7eb",
  background: "#ffffff",
  borderRadius: 10,
  padding: 12,
};

function SampleCard({
  sample,
  badge,
  badgeColor,
}: {
  sample: Sample;
  badge: string;
  badgeColor: string;
}) {
  const tags = (sample.metadata?.tags ?? []) as string[];
  return (
    <article style={cardBase}>
      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          gap: 8,
          flexWrap: "wrap",
          marginBottom: 6,
        }}
      >
        <span
          style={{
            fontSize: 11,
            padding: "2px 8px",
            background: badgeColor,
            color: "#111827",
            borderRadius: 4,
            fontWeight: 600,
            textTransform: "uppercase",
            letterSpacing: "0.04em",
          }}
        >
          {badge}
        </span>
        <span style={{ fontSize: 12, color: "#6b7280" }}>idx {sample.idx}</span>
        <span style={{ fontSize: 12, color: "#6b7280" }}>{sample.source}</span>
        {Array.isArray(tags) &&
          tags.map((t) => (
            <span
              key={t}
              style={{
                fontSize: 10,
                padding: "1px 6px",
                background: "#f3f4f6",
                borderRadius: 3,
              }}
            >
              {t}
            </span>
          ))}
      </div>
      <p style={{ margin: "0 0 4px", fontWeight: 600 }}>{sample.prompt}</p>
      <p style={{ margin: 0, color: "#374151", whiteSpace: "pre-wrap", fontSize: 14 }}>
        {sample.response}
      </p>
    </article>
  );
}

export default function DiffPage() {
  const params = useParams();
  const search = useSearchParams();
  const id = Number(params?.id);
  const from = Number(search?.get("from") ?? "");
  const to = Number(search?.get("to") ?? "");
  const [diff, setDiff] = useState<Diff | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!Number.isFinite(id) || !Number.isFinite(from) || !Number.isFinite(to)) {
      setErr("Provide ?from= and ?to= version numbers.");
      return;
    }
    void (async () => {
      try {
        const d = await fetchJson<Diff>(`/api/datasets/${id}/diff?from=${from}&to=${to}`);
        setDiff(d);
        setErr(null);
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [id, from, to]);

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!diff) return <p>Loading diff…</p>;

  return (
    <div>
      <p>
        <Link href={`/datasets/${id}`}>← Dataset</Link>
      </p>
      <h1 style={{ marginBottom: 4 }}>
        Diff: v{diff.from_version} → v{diff.to_version}
      </h1>
      <p style={{ color: "#4b5563", marginBottom: 18 }}>
        +{diff.summary.added} added · ~{diff.summary.modified} modified · −{diff.summary.removed}{" "}
        removed (from {diff.summary.from_count} → {diff.summary.to_count} samples).
      </p>

      <section style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: "1rem", color: "#16a34a" }}>
          + Added ({diff.added.length})
        </h2>
        <p style={{ color: "#6b7280", fontSize: 13, marginTop: 0 }}>
          Prompts that did not exist in v{diff.from_version}.
        </p>
        <div style={{ display: "grid", gap: 10 }}>
          {diff.added.length === 0 && <p style={{ color: "#6b7280" }}>None.</p>}
          {diff.added.map((s) => (
            <SampleCard key={`a-${s.idx}`} sample={s} badge="added" badgeColor="#dcfce7" />
          ))}
        </div>
      </section>

      <section style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: "1rem", color: "#ca8a04" }}>
          ~ Modified ({diff.modified.length})
        </h2>
        <p style={{ color: "#6b7280", fontSize: 13, marginTop: 0 }}>
          Same prompt, different response or metadata. Useful for safety/honesty rewrites.
        </p>
        <div style={{ display: "grid", gap: 16 }}>
          {diff.modified.length === 0 && <p style={{ color: "#6b7280" }}>None.</p>}
          {diff.modified.map((m) => (
            <div
              key={`m-${m.idx}`}
              style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}
            >
              <SampleCard sample={m.before} badge="before" badgeColor="#fee2e2" />
              <SampleCard sample={m.after} badge="after" badgeColor="#dcfce7" />
            </div>
          ))}
        </div>
      </section>

      <section style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: "1rem", color: "#dc2626" }}>
          − Removed ({diff.removed.length})
        </h2>
        <p style={{ color: "#6b7280", fontSize: 13, marginTop: 0 }}>
          Prompts that existed in v{diff.from_version} but not v{diff.to_version}.
        </p>
        <div style={{ display: "grid", gap: 10 }}>
          {diff.removed.length === 0 && <p style={{ color: "#6b7280" }}>None.</p>}
          {diff.removed.map((s) => (
            <SampleCard key={`r-${s.idx}`} sample={s} badge="removed" badgeColor="#fee2e2" />
          ))}
        </div>
      </section>
    </div>
  );
}
