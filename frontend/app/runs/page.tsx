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
      <h1>Training runs</h1>
      {err && <p style={{ color: "#b91c1c" }}>{err}</p>}
      <RunsTable runs={runs} />
    </div>
  );
}
