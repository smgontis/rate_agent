import { useEffect, useRef, useState } from "react";

export const STALL_MS = 18_000;
export const STALLING_PHASES = ["plan_generating", "parsing", "extracting"] as const;

export function useStallDetector(phase: string, running: boolean): { stalled: boolean } {
  const [stalled, setStalled] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }

    if (running && (STALLING_PHASES as readonly string[]).includes(phase)) {
      setStalled(false);
      timerRef.current = setTimeout(() => setStalled(true), STALL_MS);
    } else {
      setStalled(false);
    }

    return () => {
      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [phase, running]);

  return { stalled };
}
