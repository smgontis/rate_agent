import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function POST(req: NextRequest) {
  const { s3Key } = await req.json();

  const url = new URL(`${AGENT_URL}/refresh-download-url`);
  url.searchParams.set("output_s3_key", s3Key);

  const res = await fetch(url.toString(), { method: "POST" });
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
