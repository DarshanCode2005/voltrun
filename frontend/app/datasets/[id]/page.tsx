import Link from "next/link";
import { notFound } from "next/navigation";
import { fetchJson } from "@/lib/api";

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
  owner: string;
  description: string | null;
  tags: string[];
  created_at: string;
  versions: DatasetVersion[];
  latest_version: number | null;
};

export const dynamic = "force-dynamic";

export default async function DatasetDetailPage({
  params,
}: {
  params: { id: string };
}) {
  const id = Number(params.id);
  if (!Number.isFinite(id)) return notFound();
  let dataset: Dataset | null = null;
  let err: string | null = null;
  try {
    dataset = await fetchJson<Dataset>(`/api/datasets/${id}`);
  } catch (e) {
    err = String(e);
  }

  if (err) return <p style={{ color: "#b91c1c" }}>{err}</p>;
  if (!dataset) return <p>Loading…</p>;

  const versionsDesc = dataset.versions.slice().reverse();

  return (
    <div>
      <p>
        <Link href="/datasets">← Datasets</Link>
      </p>
      <h1 style={{ marginBottom: 4 }}>{dataset.name}</h1>
      <p style={{ color: "#4b5563", margin: "0 0 6px" }}>
        {dataset.description || <em>No description.</em>}
      </p>
      <p style={{ color: "#6b7280", fontSize: 13, marginBottom: 18 }}>
        Owner: {dataset.owner} · Tags: {dataset.tags.length ? dataset.tags.join(", ") : "—"}
      </p>

      <h2>Version history</h2>
      <p style={{ color: "#6b7280", fontSize: 13, marginBottom: 12 }}>
        Each version is an immutable commit with a content hash. Runs link to a specific
        version_id, so the dataset that trained a model is never ambiguous.
      </p>

      <ol style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 10 }}>
        {versionsDesc.map((v, idx) => {
          const previous = versionsDesc[idx + 1];
          return (
            <li
              key={v.id}
              style={{
                border: "1px solid #e5e7eb",
                background: "#ffffff",
                borderRadius: 10,
                padding: "12px 14px",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 16,
                  flexWrap: "wrap",
                }}
              >
                <Link
                  href={`/datasets/${dataset!.id}/versions/${v.version}`}
                  style={{ fontSize: "1.05rem", fontWeight: 600 }}
                >
                  v{v.version}
                </Link>
                <span style={{ color: "#6b7280", fontSize: 12 }}>
                  {new Date(v.created_at).toLocaleString()}
                </span>
              </div>
              <p style={{ margin: "6px 0 0", color: "#111827" }}>
                {v.change_summary || <em style={{ color: "#6b7280" }}>No change summary.</em>}
              </p>
              <p style={{ margin: "6px 0 0", color: "#6b7280", fontSize: 12 }}>
                {v.sample_count} samples · hash {v.content_hash.slice(0, 12)}… · status{" "}
                {v.status}
              </p>
              {previous && (
                <p style={{ margin: "8px 0 0", fontSize: 13 }}>
                  <Link
                    href={`/datasets/${dataset!.id}/diff?from=${previous.version}&to=${v.version}`}
                  >
                    Diff vs v{previous.version}
                  </Link>
                </p>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
