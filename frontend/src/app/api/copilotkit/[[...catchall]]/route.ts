import {
  CopilotRuntime,
  createCopilotRuntimeHandler,
} from "@copilotkit/runtime/v2";
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph";
import { NextRequest, NextResponse } from "next/server";

// Plan generation takes up to ~120s; allow 300s so the stream stays open.
export const maxDuration = 300;

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

const runtime = new CopilotRuntime({
  agents: {
    rate_extraction_agent: new LangGraphHttpAgent({
      url: `${AGENT_URL}/`,
    }),
  },
  openGenerativeUI: true,
});

const _handler = createCopilotRuntimeHandler({
  runtime,
  basePath: "/api/copilotkit",
  mode: "multi-route",
});

// Wrap the handler to log errors and stream timing for diagnostics.
async function handler(req: NextRequest): Promise<NextResponse> {
  const start = Date.now();
  const threadId = req.nextUrl.searchParams.get("threadId") ?? "";
  console.info(
    JSON.stringify({ ts: new Date().toISOString(), level: "info", msg: "copilotkit_request", method: req.method, path: req.nextUrl.pathname, thread_id: threadId })
  );
  try {
    const res = await _handler(req as never) as unknown as NextResponse;
    const elapsed = Date.now() - start;
    console.info(
      JSON.stringify({ ts: new Date().toISOString(), level: "info", msg: "copilotkit_response", status: res.status, ms: elapsed, thread_id: threadId })
    );
    return res;
  } catch (err) {
    const elapsed = Date.now() - start;
    console.error(
      JSON.stringify({ ts: new Date().toISOString(), level: "error", msg: "copilotkit_stream_error", error: String(err), ms: elapsed, thread_id: threadId })
    );
    return NextResponse.json({ error: String(err) }, { status: 500 });
  }
}

export const GET = handler;
export const POST = handler;
