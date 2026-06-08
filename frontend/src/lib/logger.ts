/**
 * Structured client-side logger for the Rate Extraction Agent frontend.
 *
 * Emits JSON lines to the browser console (visible in DevTools → Console,
 * captured by Playwright page.on("console"), and written to HAR sessions).
 *
 * Usage:
 *   import { logger } from "@/lib/logger";
 *   logger.info("session created", { sessionId, userId });
 *   logger.error("stream failed", { error: err.message, sessionId });
 */

type Level = "debug" | "info" | "warn" | "error";
type Fields = Record<string, unknown>;

function emit(level: Level, msg: string, fields: Fields = {}): void {
  const line = JSON.stringify({
    ts: new Date().toISOString(),
    level,
    msg,
    ...fields,
  });
  switch (level) {
    case "debug": console.debug(line); break;
    case "info":  console.info(line);  break;
    case "warn":  console.warn(line);  break;
    case "error": console.error(line); break;
  }
}

export const logger = {
  debug: (msg: string, fields?: Fields) => emit("debug", msg, fields),
  info:  (msg: string, fields?: Fields) => emit("info",  msg, fields),
  warn:  (msg: string, fields?: Fields) => emit("warn",  msg, fields),
  error: (msg: string, fields?: Fields) => emit("error", msg, fields),
};
