import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function POST(req: NextRequest) {
  try {
    const { s3Keys, threadId } = await req.json();

    let res: Response;
    try {
      res = await fetch(`${AGENT_URL}/upload-complete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ s3_keys: s3Keys, thread_id: threadId }),
      });
    } catch {
      return NextResponse.json(
        { error: "Backend unreachable — make sure `make backend` is running on :8123" },
        { status: 503 },
      );
    }

    const contentType = res.headers.get("content-type") ?? "";
    if (!contentType.includes("application/json")) {
      const text = await res.text();
      return NextResponse.json(
        { error: `Backend returned non-JSON response (${res.status}): ${text.slice(0, 200)}` },
        { status: res.status || 502 },
      );
    }

    const body = await res.json();
    return NextResponse.json(body, { status: res.status });
  } catch (err) {
    const message = err instanceof Error ? err.message : "Internal error";
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
