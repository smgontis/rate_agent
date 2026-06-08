"use client";

import { createContext, useContext, useRef, useCallback, ReactNode } from "react";

export interface ActiveInterrupt {
  action: string;
  args?: Record<string, unknown>;
  resolve: (value: unknown) => void;
}

interface InterruptBridgeContextValue {
  getActive: () => ActiveInterrupt | null;
  registerInterrupt: (interrupt: ActiveInterrupt) => void;
  clearInterrupt: (action: string) => void;
}

const InterruptBridgeContext = createContext<InterruptBridgeContextValue | null>(null);

export function InterruptBridgeProvider({ children }: { children: ReactNode }) {
  const activeRef = useRef<ActiveInterrupt | null>(null);

  const getActive = useCallback(() => activeRef.current, []);

  const registerInterrupt = useCallback((interrupt: ActiveInterrupt) => {
    activeRef.current = interrupt;
    window.dispatchEvent(new Event("interruptBridgeChanged"));
  }, []);

  const clearInterrupt = useCallback((action: string) => {
    if (activeRef.current?.action === action) {
      activeRef.current = null;
      window.dispatchEvent(new Event("interruptBridgeChanged"));
    }
  }, []);

  return (
    <InterruptBridgeContext.Provider value={{ getActive, registerInterrupt, clearInterrupt }}>
      {children}
    </InterruptBridgeContext.Provider>
  );
}

export function useInterruptBridge() {
  const ctx = useContext(InterruptBridgeContext);
  if (!ctx) throw new Error("useInterruptBridge must be used inside InterruptBridgeProvider");
  return ctx;
}
