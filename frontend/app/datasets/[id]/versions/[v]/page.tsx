"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { browserApiBase, fetchJson } from "@/lib/api";

type Sample = {
  id: number;
  idx: number;
  prompt: string;
  response: string;
  source: "human" | "synthetic" | "unknown";
  metadata: Record<string, unknown>;
  content_hash: string;
};

type DatasetVersion = {
  id: number;
  version: number;
  parent_version_id: number | null;
  sample_count: number;
  content_hash: string;
  change_summary: string | null;
  status: string;
  created_at: string;
};

type Dataset = {
  id: number;
  name: string;
  versions: DatasetVersion[];
  latest_version: number | null;
};

type VersionDetail = {
  dataset: Dataset;
  version: DatasetVersion;
  samples: Sample[];
  total_samples: number;
  page: number;
  page_size: number;
};

const SOURCE_FILTERS = ["human", "synthetic", "unknown"] as const;
const TAG_FILTERS = [
  "safety-refusal",
  "toxic",
  "verbose",
  "concise",
  "honest",
  "billing",
  "math",
] as const;

export default function VersionDetailPage() {
  const params = useParams();
  const router = useRouter();
  const search = useSearchParams();
  const id = Number(params?.id);
  const v = Number(params?.v);

  const [data, setData] = useState<VersionDetail | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [q, setQ] = useState(search?.get("q") ?? "");
  const [source, setSource] = useState(search?.get("source") ?? "");
  const [tag, setTag] = useState(search?.get("tag") ?? "");

  const buildQs = useCallback(() => {
    const qs = new URLSearchParams();
    if (q) qs.set("q", q);
    if (source) qs.set("source", source);
    if (tag) qs.set("tag", tag);
    qs.set("page_size", "100");
    return qs.toString();
  }, [q, source, tag]);

  const load = useCallback(async () => {
    try {
      const qs = buildQs();
      const resp = await fetchJson<VersionDetail>(
        `/api/datasets/${id}/versions/${v}${qs ? `?${qs}` : ""}`
      );
      setData(resp);
      setErr(null);
    } catch (e) {
      setErr(String(e));
    }
  }, [id, v, buildQs]);

  useEffect(() => {
    void load();
  }, [load]);

  const onApply = (e: React.FormEvent) => {
    e.preventDefault();
    const qs = buildQs();
    router.replace(`/datasets/${id}/versions/${v}${qs ? `?${qs}` : ""}`);
    void load();
  };

  const previousVersion = useMemo(() => {
    if (!data) return null;
    const list = data.dataset.versions;
    const idx = list.findIndex((x) => x.version === v);
    if (idx <= 0) return null;
    return list[idx - 1].version;
  }, [data, v]);

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!data) return <p>Loading…</p>;

  return (
    <div>
      <p>
        <Link href={`/datasets/${id}`}>← {data.dataset.name}</Link>
      </p>
      <h1 style={{ marginBottom: 4 }}>
        {data.dataset.name} <span style={{ color: "#6b7280" }}>v{data.version.version}</span>
      </h1>
      <p style={{ color: "#4b5563", margin: "0 0 6px", maxWidth: 760 }}>
        {data.version.change_summary || <em style={{ color: "#6b7280" }}>No change summary.</em>}
      </p>
      <p style={{ color: "#6b7280", fontSize: 13, marginBottom: 16 }}>
        {data.version.sample_count} samples · hash {data.version.content_hash.slice(0, 12)}… ·{" "}
        {previousVersion != null && (
          <Link href={`/datasets/${id}/diff?from=${previousVersion}&to=${v}`}>
            Diff vs v{previousVersion}
          </Link>
        )}
      </p>

      <form
        onSubmit={onApply}
        style={{
          display: "flex",
          gap: 8,
          alignItems: "center",
          flexWrap: "wrap",
          marginBottom: 12,
        }}
      >
        <input
          type="text"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search prompt or response (substring)…"
          style={{
            flex: "1 1 320px",
            padding: "8px 10px",
            border: "1px solid #d1d5db",
            borderRadius: 8,
          }}
        />
        <select
          value={source}
          onChange={(e) => setSource(e.target.value)}
          style={{ padding: "8px 10px", border: "1px solid #d1d5db", borderRadius: 8 }}
        >
          <option value="">Any source</option>
          {SOURCE_FILTERS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          value={tag}
          onChange={(e) => setTag(e.target.value)}
          style={{ padding: "8px 10px", border: "1px solid #d1d5db", borderRadius: 8 }}
        >
          <option value="">Any tag</option>
          {TAG_FILTERS.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
        <button
          type="submit"
          style={{
            padding: "8px 14px",
            background: "#111827",
            color: "#f9fafb",
            border: "none",
            borderRadius: 8,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Apply
        </button>
        {(q || source || tag) && (
          <button
            type="button"
            onClick={() => {
              setQ("");
              setSource("");
              setTag("");
              router.replace(`/datasets/${id}/versions/${v}`);
              setTimeout(() => void load(), 0);
            }}
            style={{
              padding: "8px 14px",
              background: "#e5e7eb",
              color: "#111827",
              border: "none",
              borderRadius: 8,
              cursor: "pointer",
            }}
          >
            Clear
          </button>
        )}
      </form>

      <p style={{ color: "#6b7280", fontSize: 13, marginBottom: 8 }}>
        Showing {data.samples.length} of {data.total_samples} matching samples.
      </p>

      <div style={{ display: "grid", gap: 10 }}>
        {data.samples.map((s) => {
          const tags = (s.metadata?.tags ?? []) as string[];
          return (
            <article
              key={s.id}
              style={{
                border: "1px solid #e5e7eb",
                background: "#ffffff",
                borderRadius: 10,
                padding: 12,
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "baseline",
                  gap: 12,
                  flexWrap: "wrap",
                  marginBottom: 6,
                }}
              >
                <span style={{ fontSize: 12, color: "#6b7280" }}>idx {s.idx}</span>
                <span
                  style={{
                    fontSize: 12,
                    padding: "2px 8px",
                    background: s.source === "synthetic" ? "#fef3c7" : "#e0e7ff",
                    color: "#111827",
                    borderRadius: 999,
                  }}
                >
                  {s.source}
                </span>
                {Array.isArray(tags) &&
                  tags.map((t) => (
                    <span
                      key={t}
                      style={{
                        fontSize: 11,
                        padding: "2px 6px",
                        background: t === "safety-refusal" ? "#dcfce7" : "#f3f4f6",
                        color: "#111827",
                        borderRadius: 4,
                      }}
                    >
                      {t}
                    </span>
                  ))}
              </div>
              <p style={{ margin: "0 0 4px", fontWeight: 600 }}>{s.prompt}</p>
              <p style={{ margin: 0, color: "#374151", whiteSpace: "pre-wrap" }}>{s.response}</p>
            </article>
          );
        })}
        {data.samples.length === 0 && (
          <p style={{ color: "#6b7280" }}>No samples match these filters.</p>
        )}
      </div>

      <p style={{ marginTop: 18, fontSize: 12, color: "#6b7280" }}>
        API:{" "}
        <code>
          {browserApiBase}/api/datasets/{id}/versions/{v}
        </code>
      </p>
    </div>
  );
}
