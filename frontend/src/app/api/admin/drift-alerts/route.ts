import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function GET(req: NextRequest) {
  const resolved = req.nextUrl.searchParams.get("resolved") === "true";
  const res = await fetch(`${AGENT_URL}/drift-alerts?resolved=${resolved}`);
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
