import { traces } from "../traces";
export function GET() {
  return new Response(traces, {
    headers: { "Content-Type": "image/svg+xml" },
  });
}
