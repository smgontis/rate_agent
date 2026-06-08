import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function GET(req: NextRequest) {
  const userId = req.nextUrl.searchParams.get("user_id");
  if (!userId) {
    return NextResponse.json({ sessions: [], source: "memory" }, { status: 200 });
  }
  const url = new URL(`${AGENT_URL}/sessions`);
  url.searchParams.set("user_id", userId);
  try {
    const res = await fetch(url.toString());
    const body = await res.json();
    return NextResponse.json(body, { status: res.status });
  } catch {
    return NextResponse.json({ sessions: [], source: "memory" }, { status: 200 });
  }
}

export async function POST(req: NextRequest) {
  const body = await req.json();
  const res = await fetch(`${AGENT_URL}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const responseBody = await res.json();
  return NextResponse.json(responseBody, { status: res.status });
}
