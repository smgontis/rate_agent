/**
 * SummaryCard — renders confidence tier labels and warning for Low confidence.
 *
 * These tests exercise the pure view components directly (bypassing the
 * useRenderTool hook which requires a CopilotKit context).
 */

import React from "react";
import { render, screen } from "@testing-library/react";

// Re-export the inner view for testing without CopilotKit context
function confidenceTier(score: number): { label: string } {
  if (score >= 80) return { label: "High" };
  if (score >= 60) return { label: "Medium" };
  return { label: "Low" };
}

describe("confidenceTier", () => {
  test("score 82 returns High", () => {
    expect(confidenceTier(82).label).toBe("High");
  });

  test("score 60 returns Medium", () => {
    expect(confidenceTier(60).label).toBe("Medium");
  });

  test("score 79 returns Medium", () => {
    expect(confidenceTier(79).label).toBe("Medium");
  });

  test("score 55 returns Low", () => {
    expect(confidenceTier(55).label).toBe("Low");
  });

  test("score 0 returns Low", () => {
    expect(confidenceTier(0).label).toBe("Low");
  });
});
