import Link from "next/link";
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

type ListResponse = { datasets: Dataset[] };

export const dynamic = "force-dynamic";

export default async function DatasetsPage() {
  let datasets: Dataset[] = [];
  let err: string | null = null;
  try {
    const data = await fetchJson<ListResponse>("/api/datasets");
    datasets = data.datasets;
  } catch (e) {
    err = String(e);
  }

  return (
    <div>
      <h1 style={{ marginBottom: 8 }}>Datasets</h1>
      <p style={{ color: "#111827", fontWeight: 600, maxWidth: 760, marginBottom: 6 }}>
        Git-style versioning for the corpus your model is actually learning from
      </p>
      <p style={{ color: "#4b5563", maxWidth: 760, marginBottom: 18 }}>
        Each commit is an immutable <code>dataset_version</code> with a content hash; runs link to
        the exact version they trained on. Click a version to inspect samples or open a diff to see
        what changed.
      </p>
      {err && <p style={{ color: "#b91c1c" }}>{err}</p>}
      {!datasets.length && !err && (
        <p style={{ color: "#6b7280" }}>
          No datasets yet. Try <code>POST /api/datasets</code>.
        </p>
      )}
      <div style={{ display: "grid", gap: 16 }}>
        {datasets.map((d) => (
          <article
            key={d.id}
            style={{
              border: "1px solid #e5e7eb",
              background: "#ffffff",
              borderRadius: 10,
              padding: 16,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 16 }}>
              <div>
                <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
                  <Link href={`/datasets/${d.id}`}>{d.name}</Link>
                </h2>
                <p style={{ color: "#6b7280", margin: "4px 0 0", fontSize: 13 }}>
                  {d.description || "No description."}
                </p>
                <p style={{ color: "#6b7280", margin: "6px 0 0", fontSize: 12 }}>
                  Owner: {d.owner} · Tags:{" "}
                  {d.tags.length ? d.tags.join(", ") : <em>none</em>}
                </p>
              </div>
              <div style={{ textAlign: "right", minWidth: 160 }}>
                <p style={{ margin: 0, fontWeight: 600 }}>
                  {d.versions.length} version{d.versions.length === 1 ? "" : "s"}
                </p>
                {d.latest_version != null && (
                  <p style={{ margin: "4px 0 0", color: "#4b5563", fontSize: 13 }}>
                    Latest: <code>v{d.latest_version}</code>
                  </p>
                )}
              </div>
            </div>
            {d.versions.length > 0 && (
              <div style={{ marginTop: 12, display: "flex", flexWrap: "wrap", gap: 6 }}>
                {d.versions
                  .slice()
                  .reverse()
                  .map((v) => (
                    <Link
                      key={v.id}
                      href={`/datasets/${d.id}/versions/${v.version}`}
                      style={{
                        fontSize: 12,
                        padding: "4px 8px",
                        border: "1px solid #d1d5db",
                        borderRadius: 999,
                        background: "#f9fafb",
                        color: "#111827",
                      }}
                    >
                      v{v.version} · {v.sample_count} samples
                    </Link>
                  ))}
              </div>
            )}
            {d.versions.length >= 2 && (
              <p style={{ marginTop: 10, fontSize: 13 }}>
                <Link
                  href={`/datasets/${d.id}/diff?from=${d.versions[d.versions.length - 2].version}&to=${d.latest_version}`}
                >
                  See diff: v{d.versions[d.versions.length - 2].version} → v{d.latest_version}
                </Link>
              </p>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
