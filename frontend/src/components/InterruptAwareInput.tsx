"use client";

import React, { useState, useEffect, useCallback } from "react";
import { CopilotChatInput, type CopilotChatInputProps } from "@copilotkit/react-core/v2";

// CopilotKit's slot type requires the component to carry the same static namespace
// members as CopilotChatInput (SendButton, TextArea, etc.). We cast via this helper.
type InputSlotComponent = typeof CopilotChatInput;
import { useInterruptAwareInput } from "@/hooks/useInterruptAwareInput";
import { useInterruptBridge } from "@/contexts/InterruptBridgeContext";
import { ModelSelector, type ModelId } from "@/components/ModelSelector";

// Props forwarded from the stable ref — avoids remounting when these values change.
// BUG-02 FIX: frequently-changing values (running, phase, model) are passed via a
// MutableRefObject so the component factory never recreates on phase transitions.
export interface InputPropsRef {
  running: boolean;
  effectivePhase: string;
  selectedModel?: ModelId;
  setSelectedModel?: (id: ModelId) => void;
}

interface Props extends CopilotChatInputProps {
  hasDocuments: boolean;
  // New stable-ref pattern (preferred)
  propsRef?: React.RefObject<InputPropsRef>;
  // Legacy direct props (kept for backward compat when propsRef is not provided)
  running?: boolean;
  phase?: string;
  selectedModel?: ModelId;
  onModelChange?: (modelId: ModelId) => void;
}

/**
 * Custom input slot for CopilotChat — correct CopilotKit v2 pattern.
 *
 * Pass as a component reference (not JSX) to the `input` slot:
 *   <CopilotChat input={makeInterruptAwareInput(hasDocuments, propsRef)} />
 *
 * CopilotKit passes all its internal props (onSubmitMessage, onAddFile,
 * isRunning, textArea, sendButton, etc.) to this component. We intercept
 * onSubmitMessage to route through interrupt logic, then render the
 * standard CopilotChatInput with the rest unchanged.
 */
export function InterruptAwareInput({
  hasDocuments,
  propsRef,
  running: runningProp,
  phase,
  selectedModel: selectedModelProp,
  onModelChange,
  onSubmitMessage,
  ...rest
}: Props) {
  // Read from ref (stable, no remount) or fall back to direct props (legacy)
  const running = propsRef ? (propsRef.current?.running ?? false) : (runningProp ?? false);
  const effectivePhase = propsRef ? (propsRef.current?.effectivePhase ?? "") : (phase ?? "");
  const selectedModel = propsRef ? propsRef.current?.selectedModel : selectedModelProp;
  const setSelectedModel = propsRef ? propsRef.current?.setSelectedModel : onModelChange;

  const { getActive } = useInterruptBridge();
  const { handleSubmit, placeholder } = useInterruptAwareInput(hasDocuments, running, effectivePhase);

  // Re-render when interrupt bridge changes so Reply badge updates
  const [, forceUpdate] = useState(0);
  useEffect(() => {
    const handler = () => forceUpdate((n) => n + 1);
    window.addEventListener("interruptBridgeChanged", handler);
    return () => window.removeEventListener("interruptBridgeChanged", handler);
  }, []);

  const isInterruptActive = !!getActive();

  const wrappedSubmit = useCallback(
    (value: string) => {
      const consumed = handleSubmit(value);
      if (!consumed) onSubmitMessage?.(value);
    },
    [handleSubmit, onSubmitMessage],
  );

  return (
    <div className="w-full">
      <CopilotChatInput
        {...rest}
        onSubmitMessage={wrappedSubmit}
        textArea={{ placeholder, style: { minHeight: "72px" } }}
      >
        {({ textArea, sendButton, addMenuButton }) => (
          <div
            data-copilotkit
            className="pointer-events-none relative z-20"
            style={{ paddingBottom: "var(--copilotkit-license-banner-offset, 0px)" }}
          >
            <div className="max-w-3xl mx-auto px-4 pb-4">
              {isInterruptActive && (
                <div className="flex items-center px-1 pb-1">
                  <span className="text-[10px] text-brand-600 font-medium px-1.5 py-0.5 bg-brand-100 rounded">
                    Reply
                  </span>
                </div>
              )}
              {/* Two-row input: textarea on top, action bar on bottom */}
              <div
                className="pointer-events-auto rounded-[28px] bg-white cursor-text"
                style={{ boxShadow: "0 4px 4px 0 #0000000a, 0 0 1px 0 #0000009e" }}
                onClick={(e) => {
                  const target = e.target as HTMLElement;
                  if (target.tagName !== "BUTTON" && !target.closest("button")) {
                    (e.currentTarget as HTMLElement).querySelector("textarea")?.focus();
                  }
                }}
              >
                <div className="px-4 pt-3 pb-0">
                  {textArea}
                </div>
                <div className="flex items-center justify-between px-2 py-2">
                  <div className="flex items-center gap-1">
                    {addMenuButton}
                    {selectedModel && setSelectedModel && (
                      <ModelSelector value={selectedModel} onChange={setSelectedModel} disabled={running} inline />
                    )}
                  </div>
                  {sendButton}
                </div>
              </div>
            </div>
          </div>
        )}
      </CopilotChatInput>
    </div>
  );
}

/**
 * Factory that closes over `hasDocuments` and a stable ref for frequently-changing
 * props, returning a stable component reference for the CopilotChat `input` slot.
 *
 * BUG-02 FIX: By depending only on hasDocuments (not running/phase/model), the
 * factory is only called when a file is first attached — the component function
 * identity stays stable, so CopilotKit never unmounts/remounts the textarea.
 *
 * Usage:
 *   const inputPropsRef = useRef<InputPropsRef>({ running, effectivePhase, selectedModel, setSelectedModel });
 *   useEffect(() => { inputPropsRef.current = { ... }; });  // keep ref fresh every render
 *   const inputComponent = useMemo(
 *     () => makeInterruptAwareInput(!!session.fileNames?.length, inputPropsRef),
 *     [!!session.fileNames?.length],                        // stable — never triggers on phase change
 *   );
 *   <CopilotChat input={inputComponent} />
 */
export function makeInterruptAwareInput(
  hasDocuments: boolean,
  propsRef?: React.RefObject<InputPropsRef>,
): InputSlotComponent {
  function WrappedInput(props: CopilotChatInputProps) {
    return (
      <InterruptAwareInput
        {...props}
        hasDocuments={hasDocuments}
        propsRef={propsRef}
      />
    );
  }
  // Copy CopilotChatInput's static namespace members so CopilotKit's SlotValue
  // type check passes — the slot system uses typeof CopilotChatInput.
  return Object.assign(WrappedInput, {
    SendButton: CopilotChatInput.SendButton,
    ToolbarButton: CopilotChatInput.ToolbarButton,
    StartTranscribeButton: CopilotChatInput.StartTranscribeButton,
    CancelTranscribeButton: CopilotChatInput.CancelTranscribeButton,
    FinishTranscribeButton: CopilotChatInput.FinishTranscribeButton,
    AddMenuButton: CopilotChatInput.AddMenuButton,
    TextArea: CopilotChatInput.TextArea,
    AudioRecorder: CopilotChatInput.AudioRecorder,
    Disclaimer: CopilotChatInput.Disclaimer,
  }) as unknown as InputSlotComponent;
}
