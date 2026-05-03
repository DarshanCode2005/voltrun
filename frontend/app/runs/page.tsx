import { RunsTable, type RunRow } from "@/components/RunsTable";
import { fetchJson } from "@/lib/api";

type List = { runs: RunRow[] };

export default async function RunsPage() {
  let runs: RunRow[] = [];
  let err: string | null = null;
  try {
    const data = await fetchJson<List>("/api/runs");
    runs = data.runs;
  } catch (e) {
    err = String(e);
  }

  return (
    <div>
      <h1 style={{ marginBottom: 8 }}>Training runs</h1>
      <p style={{ color: "#111827", fontWeight: 600, maxWidth: 760, marginBottom: 6 }}>
        Every run is pinned to a dataset version, a method, and a GPU node
      </p>
      <p style={{ color: "#4b5563", maxWidth: 760, marginBottom: 16 }}>
        Click a model to see its loss curve, eval suite results, and a one-click <em>Trace
        lineage</em> from any output back to the training samples that produced it. Compare any
        two runs in <code>/runs/compare</code>.
      </p>
      {err && <p style={{ color: "#b91c1c" }}>{err}</p>}
      <RunsTable runs={runs} />
    </div>
  );
}
