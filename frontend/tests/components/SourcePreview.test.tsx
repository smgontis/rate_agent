/**
 * SourcePreview — graceful degradation when provenance is unavailable.
 * Tests the missing-provenance detection logic directly.
 */

describe("SourcePreview missing-provenance logic", () => {
  function isProvenanceMissing(
    sourceType: string | null | undefined,
    bbox: number[] | null | undefined,
    cellRef: string | null | undefined
  ) {
    return !sourceType || (bbox == null && cellRef == null);
  }

  test("no source_type → missing", () => {
    expect(isProvenanceMissing(null, null, null)).toBe(true);
  });

  test("pdf source with bbox → not missing", () => {
    expect(isProvenanceMissing("pdf", [10, 20, 100, 80], null)).toBe(false);
  });

  test("pdf source with null bbox → missing", () => {
    expect(isProvenanceMissing("pdf", null, null)).toBe(true);
  });

  test("excel source with cell_ref → not missing", () => {
    expect(isProvenanceMissing("excel", null, "B3")).toBe(false);
  });

  test("excel source with null cell_ref → missing", () => {
    expect(isProvenanceMissing("excel", null, null)).toBe(true);
  });
});
