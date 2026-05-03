/** Appended to `/api/nodes` and `/api/nodes/stream` when demo mode hides seeded placeholder nodes. */
export function nodesQuerySuffix(): string {
  if (process.env.NEXT_PUBLIC_HIDE_SEED_NODES === "true") {
    return "?exclude_seed=true";
  }
  return "";
}
