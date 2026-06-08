import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function GET(req: NextRequest) {
  const formatName = req.nextUrl.searchParams.get("format_name") || "";
  const limit = req.nextUrl.searchParams.get("limit") || "20";

  const url = new URL(`${AGENT_URL}/skill-experiences`);
  if (formatName) url.searchParams.set("format_name", formatName);
  url.searchParams.set("limit", limit);

  const res = await fetch(url.toString());
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
