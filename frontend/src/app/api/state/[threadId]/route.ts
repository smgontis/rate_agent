import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL ?? "http://localhost:8123";

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ threadId: string }> }
) {
  const { threadId } = await params;
  const userId = req.nextUrl.searchParams.get("user_id") ?? "";
  try {
    const backendUrl = new URL(`${AGENT_URL}/state/${threadId}`);
    if (userId) backendUrl.searchParams.set("user_id", userId);
    const res = await fetch(backendUrl.toString());
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ error: "Failed to fetch state" }, { status: 500 });
  }
}
