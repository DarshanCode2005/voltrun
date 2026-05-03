import { Suspense } from "react";
import CompareClient from "./CompareClient";

export const dynamic = "force-dynamic";

export default function RunCompareLandingPage() {
  return (
    <Suspense fallback={<p>Loading…</p>}>
      <CompareClient />
    </Suspense>
  );
}
