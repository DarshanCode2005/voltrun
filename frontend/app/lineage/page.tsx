import { Suspense } from "react";
import LineageClient from "./LineageClient";

export const dynamic = "force-dynamic";

export default function LineagePage() {
  return (
    <Suspense fallback={<p>Loading…</p>}>
      <LineageClient />
    </Suspense>
  );
}
