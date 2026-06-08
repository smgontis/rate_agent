import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function GET(req: NextRequest) {
  const status = req.nextUrl.searchParams.get("status") || "pending";
  const res = await fetch(`${AGENT_URL}/skill-drafts?status=${status}`);
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
