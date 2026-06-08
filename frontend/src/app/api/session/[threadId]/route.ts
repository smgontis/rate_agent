import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function DELETE(
  _req: NextRequest,
  { params }: { params: Promise<{ threadId: string }> }
) {
  const { threadId } = await params;
  const res = await fetch(`${AGENT_URL}/session/${encodeURIComponent(threadId)}`, {
    method: "DELETE",
  });
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
