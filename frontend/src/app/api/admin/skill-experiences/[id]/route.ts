import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

export async function DELETE(
  _req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const res = await fetch(`${AGENT_URL}/skill-experiences/${id}`, {
    method: "DELETE",
  });
  const body = await res.json();
  return NextResponse.json(body, { status: res.status });
}
