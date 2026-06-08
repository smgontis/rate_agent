import { renderHook, act } from "@testing-library/react";
import { useStallDetector, STALL_MS, STALLING_PHASES } from "../useStallDetector";

describe("useStallDetector", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  // Happy paths
  test("stalled becomes true after STALL_MS when running in a stalling phase", () => {
    const { result } = renderHook(() =>
      useStallDetector("plan_generating", true)
    );
    expect(result.current.stalled).toBe(false);
    act(() => { jest.advanceTimersByTime(STALL_MS); });
    expect(result.current.stalled).toBe(true);
  });

  test("stalled resets to false immediately when phase changes to non-stalling", () => {
    const { result, rerender } = renderHook(
      ({ phase, running }) => useStallDetector(phase, running),
      { initialProps: { phase: "plan_generating", running: true } }
    );
    act(() => { jest.advanceTimersByTime(STALL_MS); });
    expect(result.current.stalled).toBe(true);

    rerender({ phase: "plan_ready", running: true });
    expect(result.current.stalled).toBe(false);
  });

  test("stalled resets to false immediately when running becomes false", () => {
    const { result, rerender } = renderHook(
      ({ phase, running }) => useStallDetector(phase, running),
      { initialProps: { phase: "plan_generating", running: true } }
    );
    act(() => { jest.advanceTimersByTime(STALL_MS); });
    expect(result.current.stalled).toBe(true);

    rerender({ phase: "plan_generating", running: false });
    expect(result.current.stalled).toBe(false);
  });

  // Edge cases
  test("timer never starts when running is false even in a stalling phase", () => {
    const { result } = renderHook(() =>
      useStallDetector("plan_generating", false)
    );
    act(() => { jest.advanceTimersByTime(STALL_MS * 2); });
    expect(result.current.stalled).toBe(false);
  });

  test("timer never starts for non-stalling phase even when running", () => {
    const { result } = renderHook(() =>
      useStallDetector("idle", true)
    );
    act(() => { jest.advanceTimersByTime(STALL_MS * 2); });
    expect(result.current.stalled).toBe(false);
  });

  test("timer resets when transitioning between two stalling phases before STALL_MS", () => {
    const { result, rerender } = renderHook(
      ({ phase, running }) => useStallDetector(phase, running),
      { initialProps: { phase: "plan_generating", running: true } }
    );
    act(() => { jest.advanceTimersByTime(STALL_MS - 1000); });
    expect(result.current.stalled).toBe(false);

    // Transition to another stalling phase — resets timer
    rerender({ phase: "parsing", running: true });
    act(() => { jest.advanceTimersByTime(1000); }); // would have fired if not reset
    expect(result.current.stalled).toBe(false);

    // Full STALL_MS from the new phase must elapse
    act(() => { jest.advanceTimersByTime(STALL_MS - 1000); });
    expect(result.current.stalled).toBe(true);
  });

  test("re-render with the same prop values does not reset timer (R5)", () => {
    const { result, rerender } = renderHook(
      ({ phase, running }) => useStallDetector(phase, running),
      { initialProps: { phase: "plan_generating", running: true } }
    );
    act(() => { jest.advanceTimersByTime(STALL_MS - 1000); });

    // Re-render with identical values — React dep array prevents effect re-run
    rerender({ phase: "plan_generating", running: true });
    act(() => { jest.advanceTimersByTime(1000); });
    expect(result.current.stalled).toBe(true); // timer completed uninterrupted
  });

  test("no setState after unmount when timer is pending", () => {
    const consoleSpy = jest.spyOn(console, "error").mockImplementation(() => {});
    const { unmount } = renderHook(() =>
      useStallDetector("plan_generating", true)
    );
    unmount();
    act(() => { jest.advanceTimersByTime(STALL_MS * 2); });
    expect(consoleSpy).not.toHaveBeenCalledWith(
      expect.stringContaining("setState")
    );
    consoleSpy.mockRestore();
  });

  // Error path
  test("stalled is false for error phase", () => {
    const { result } = renderHook(() =>
      useStallDetector("error", true)
    );
    act(() => { jest.advanceTimersByTime(STALL_MS * 2); });
    expect(result.current.stalled).toBe(false);
  });

  // All three stalling phases
  test.each(STALLING_PHASES)(
    "stalled fires for stalling phase: %s",
    (stallingPhase) => {
      const { result } = renderHook(() =>
        useStallDetector(stallingPhase, true)
      );
      act(() => { jest.advanceTimersByTime(STALL_MS); });
      expect(result.current.stalled).toBe(true);
    }
  );
});
