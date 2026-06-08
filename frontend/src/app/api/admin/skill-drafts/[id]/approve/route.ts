import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function POST(
  req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const body = await req.json().catch(() => ({}));
  const notes = body.reviewer_notes || "";

  const url = new URL(`${AGENT_URL}/skill-drafts/${id}/approve`);
  url.searchParams.set("reviewer_notes", notes);

  const res = await fetch(url.toString(), { method: "POST" });
  const resBody = await res.json();
  return NextResponse.json(resBody, { status: res.status });
}
