"""
E2E browser capture script — Playwright Python.

Runs a full end-to-end session against http://localhost:3000 and captures:
  - HAR file  : all network traffic (requests + responses + timings)
  - Console log: every browser console.log/info/warn/error line
  - Screenshots: taken at key milestones

Usage
-----
  # Install playwright if needed:
  pip install playwright
  playwright install chromium

  # Run (app must be running via `make dev`):
  python backend/tests/e2e_playwright_capture.py

  # Optionally specify the Excel file to upload:
  python backend/tests/e2e_playwright_capture.py --file "Test data/2024 Annuitization Mortality with Improvement.xlsx"

Output files written to ./logs/e2e_<timestamp>/
  network.har         — all network traffic (open in Chrome DevTools → Network → Import HAR)
  console.jsonl       — one JSON object per browser console line
  backend.log         — copy of backend stdout if LOG_FILE env var is set
  screenshots/        — PNG snapshots at each step

The HAR file is the most valuable artifact for diagnosing BUG-V2-00 — you can
see exactly which SSE events were sent by the backend vs what the frontend received.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime
import json
import os
import sys
from pathlib import Path

try:
    from playwright.async_api import async_playwright, ConsoleMessage, Page
except ImportError:
    print("ERROR: playwright not installed. Run: pip install playwright && playwright install chromium")
    sys.exit(1)

BASE_URL = os.environ.get("APP_URL", "http://localhost:3000")
EMAIL = os.environ.get("TEST_EMAIL", "sm_gontis@exlservice.com")
PASSWORD = os.environ.get("TEST_PASSWORD", "918273@aB")
DEFAULT_FILE = Path(__file__).parents[2] / "Test data" / "2024 Annuitization Mortality with Improvement.xlsx"
EXTRACTION_INTENT = "use Qx Table for rate extract and use male and band as 1"

# How long to wait for each major phase (seconds)
PARSE_TIMEOUT = 60
PLAN_TIMEOUT = 120
EXTRACT_TIMEOUT = 180
EXPORT_TIMEOUT = 60


def _now() -> str:
    return datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")


async def _screenshot(page: Page, out_dir: Path, name: str) -> None:
    path = out_dir / "screenshots" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    await page.screenshot(path=str(path), full_page=False)
    print(f"  📸 screenshot → {path.name}")


async def _wait_for_text(page: Page, text: str, timeout: int = 60) -> bool:
    """Poll page body for `text`, return True if found within timeout."""
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        content = await page.evaluate("document.body.innerText")
        if text.lower() in content.lower():
            return True
        await asyncio.sleep(3)
    return False


async def run(file_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    har_path = out_dir / "network.har"
    console_path = out_dir / "console.jsonl"

    console_lines: list[dict] = []

    def _on_console(msg: ConsoleMessage) -> None:
        entry = {
            "ts": datetime.datetime.utcnow().isoformat() + "Z",
            "type": msg.type,
            "text": msg.text,
        }
        # Try to parse JSON emitted by our structured logger
        try:
            parsed = json.loads(msg.text)
            entry["parsed"] = parsed
        except (json.JSONDecodeError, ValueError):
            pass
        console_lines.append(entry)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        context = await browser.new_context(
            record_har_path=str(har_path),
            record_har_mode="full",
            viewport={"width": 1920, "height": 960},
        )
        page = await context.new_page()
        page.on("console", _on_console)

        # Also capture uncaught page errors
        page.on("pageerror", lambda err: console_lines.append({
            "ts": datetime.datetime.utcnow().isoformat() + "Z",
            "type": "pageerror",
            "text": str(err),
        }))

        print(f"\n{'='*60}")
        print(f"E2E Capture  →  {out_dir}")
        print(f"{'='*60}\n")

        # ---------------------------------------------------------------
        # Step 1: Navigate (may auto-redirect to dashboard if already logged in)
        # ---------------------------------------------------------------
        print("Step 1: Navigate to app")
        await page.goto(BASE_URL, wait_until="networkidle")
        await _screenshot(page, out_dir, "01_start")

        # Login if needed
        if "/dashboard" not in page.url:
            print("Step 1b: Login")
            await page.fill('input[type="email"], input[name="email"]', EMAIL)
            await page.fill('input[type="password"], input[name="password"]', PASSWORD)
            await page.keyboard.press("Enter")
            await page.wait_for_url("**/dashboard**", timeout=15_000)
            await _screenshot(page, out_dir, "02_dashboard")

        # ---------------------------------------------------------------
        # Step 2: Create new session
        # ---------------------------------------------------------------
        print("Step 2: Create new session")
        new_btn = page.locator("button", has_text="New session")
        await new_btn.click()
        await page.wait_for_url("**/session/**", timeout=10_000)
        session_url = page.url
        session_id = session_url.rstrip("/").split("/")[-1]
        print(f"  session_id = {session_id}")
        await _screenshot(page, out_dir, "03_session_empty")

        # ---------------------------------------------------------------
        # Step 3: Inject file and send first message
        # ---------------------------------------------------------------
        print(f"Step 3: Upload file → {file_path.name}")
        file_input = page.locator('input[type="file"]')
        await file_input.set_input_files(str(file_path.resolve()))
        await asyncio.sleep(0.5)

        textarea = page.locator("textarea")
        await textarea.click()
        await textarea.fill(f"Please extract the rates from the Qx Table sheet, Female rates only")
        await page.keyboard.press("Enter")
        await asyncio.sleep(2)
        await _screenshot(page, out_dir, "04_after_send")

        # ---------------------------------------------------------------
        # Step 4: Wait for parse to complete
        # ---------------------------------------------------------------
        print(f"Step 4: Waiting for parse (up to {PARSE_TIMEOUT}s)…")
        found = await _wait_for_text(page, "sheets found", timeout=PARSE_TIMEOUT)
        status = "✅" if found else "❌ TIMEOUT"
        print(f"  parse complete: {status}")
        await _screenshot(page, out_dir, "05_parse_complete")

        # ---------------------------------------------------------------
        # Step 5: Send extraction intent
        # ---------------------------------------------------------------
        print("Step 5: Send extraction intent")
        textarea = page.locator("textarea")
        await textarea.click()
        await textarea.fill(EXTRACTION_INTENT)
        await page.keyboard.press("Enter")
        await asyncio.sleep(2)
        await _screenshot(page, out_dir, "06_intent_sent")

        # ---------------------------------------------------------------
        # Step 6: Wait for plan confirmation prompt
        # ---------------------------------------------------------------
        print(f"Step 6: Waiting for plan/confirm prompt (up to {PLAN_TIMEOUT}s)…")
        found = await _wait_for_text(page, "confirm", timeout=PLAN_TIMEOUT)
        status = "✅" if found else "❌ TIMEOUT"
        print(f"  plan ready: {status}")
        await _screenshot(page, out_dir, "07_plan_ready")

        # ---------------------------------------------------------------
        # Step 7: Confirm plan
        # ---------------------------------------------------------------
        print("Step 7: Confirm plan")
        textarea = page.locator("textarea")
        await textarea.click()
        await textarea.fill("confirm")
        await page.keyboard.press("Enter")
        await asyncio.sleep(2)
        await _screenshot(page, out_dir, "08_confirmed")

        # ---------------------------------------------------------------
        # Step 8: Wait for extraction + approval prompt
        # ---------------------------------------------------------------
        print(f"Step 8: Waiting for extraction + approval (up to {EXTRACT_TIMEOUT}s)…")
        found = await _wait_for_text(page, "approve", timeout=EXTRACT_TIMEOUT)
        status = "✅" if found else "❌ TIMEOUT"
        print(f"  approval ready: {status}")
        await _screenshot(page, out_dir, "09_approval_ready")

        # ---------------------------------------------------------------
        # Step 9: Approve
        # ---------------------------------------------------------------
        print("Step 9: Approve export")
        textarea = page.locator("textarea")
        await textarea.click()
        await textarea.fill("approve")
        await page.keyboard.press("Enter")
        await asyncio.sleep(3)

        # ---------------------------------------------------------------
        # Step 10: Wait for export ready
        # ---------------------------------------------------------------
        print(f"Step 10: Waiting for export ready (up to {EXPORT_TIMEOUT}s)…")
        found = await _wait_for_text(page, "Export ready", timeout=EXPORT_TIMEOUT)
        status = "✅" if found else "❌ TIMEOUT"
        print(f"  export: {status}")
        await _screenshot(page, out_dir, "10_export_done")

        # ---------------------------------------------------------------
        # Capture DOM message count for BUG-V2-00 diagnosis
        # ---------------------------------------------------------------
        msg_count = await page.evaluate("""
          var w = document.querySelector('[class*="copilotKitMessages"]');
          if (!w) return {count: 0, texts: []};
          var items = Array.from(w.children).map(function(c, i) {
            return {i: i, h: Math.round(c.getBoundingClientRect().height), t: c.innerText.slice(0, 60)};
          });
          return {count: items.length, items: items};
        """)
        print(f"\n  CopilotKit message nodes: {msg_count.get('count', '?')}")
        for item in msg_count.get("items", []):
            print(f"    [{item['i']}] h={item['h']}  {item['t']!r}")

        # ---------------------------------------------------------------
        # Close context — this flushes the HAR file
        # ---------------------------------------------------------------
        await context.close()
        await browser.close()

    # Write console log
    with open(console_path, "w", encoding="utf-8") as f:
        for line in console_lines:
            f.write(json.dumps(line) + "\n")

    print(f"\n{'='*60}")
    print(f"Capture complete:")
    print(f"  HAR file   : {har_path}")
    print(f"  Console log: {console_path}  ({len(console_lines)} lines)")
    print(f"  Screenshots: {out_dir / 'screenshots'}/")
    print(f"\nTo inspect the HAR:")
    print(f"  Chrome → F12 → Network → Import → select {har_path.name}")
    print(f"  Filter by  XHR  or search 'copilotkit' to see SSE streams")
    print(f"{'='*60}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="E2E Playwright capture for Rate Extraction Agent")
    parser.add_argument("--file", default=str(DEFAULT_FILE), help="Path to Excel/PDF file to upload")
    parser.add_argument("--out", default="", help="Output directory (default: logs/e2e_<timestamp>)")
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    out_dir = Path(args.out) if args.out else Path("logs") / f"e2e_{_now()}"
    asyncio.run(run(file_path, out_dir))


if __name__ == "__main__":
    main()
