import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function POST(req: NextRequest) {
  try {
    const { filename, contentType, threadId } = await req.json();

    const url = new URL(`${AGENT_URL}/upload-url`);
    url.searchParams.set("filename", filename);
    url.searchParams.set("content_type", contentType);
    url.searchParams.set("thread_id", threadId);

    let res: Response;
    try {
      res = await fetch(url.toString(), { method: "POST" });
    } catch {
      return NextResponse.json(
        { error: "Backend unreachable — make sure `make backend` is running on :8123" },
        { status: 503 },
      );
    }

    const ct = res.headers.get("content-type") ?? "";
    if (!ct.includes("application/json")) {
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
