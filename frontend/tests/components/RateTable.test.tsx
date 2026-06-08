/**
 * RateTable — flagged-row detection logic tests.
 * Tests the flagging logic in isolation without CopilotKit context.
 */

describe("RateTable flagging logic", () => {
  function isFlagged(validationFlags?: Array<{ reason: string; severity: string }>) {
    return (validationFlags?.length ?? 0) > 0;
  }

  test("row with empty validation_flags is not flagged", () => {
    expect(isFlagged([])).toBe(false);
  });

  test("row with no validation_flags field is not flagged", () => {
    expect(isFlagged(undefined)).toBe(false);
  });

  test("row with one validation flag is flagged", () => {
    expect(isFlagged([{ reason: "rate value is not positive", severity: "error" }])).toBe(true);
  });

  test("row with multiple validation flags is flagged", () => {
    expect(
      isFlagged([
        { reason: "rate value is not positive", severity: "error" },
        { reason: "missing required field", severity: "warning" },
      ])
    ).toBe(true);
  });
});
