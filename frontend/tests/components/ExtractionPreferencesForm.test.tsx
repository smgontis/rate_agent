/**
 * ExtractionPreferencesForm / QuestionField — rendering and interaction logic.
 * Components are inlined here (same pattern as SummaryCard.test.tsx) to avoid
 * pulling in the CopilotKit context required by useAgentActions.tsx.
 */

import React, { useRef, useState } from "react";
import { render, screen, fireEvent } from "@testing-library/react";

// ---------------------------------------------------------------------------
// Inline copies of the components under test
// (mirrors the implementations in frontend/src/hooks/useAgentActions.tsx)
// ---------------------------------------------------------------------------

interface Question {
  id: string;
  type: "multiple_choice" | "yes_no" | "text";
  question: string;
  options?: string[];
  allow_other?: boolean;
}

function QuestionField({ q, onChange }: { q: Question; onChange: (val: string) => void }) {
  const [otherSelected, setOtherSelected] = useState(false);

  if (q.type === "yes_no") {
    return (
      <div>
        {["Yes", "No"].map((opt) => (
          <button key={opt} type="button" onClick={() => onChange(opt.toLowerCase())}>
            {opt}
          </button>
        ))}
      </div>
    );
  }

  if (q.type === "multiple_choice") {
    return (
      <div>
        {q.options?.map((opt) => (
          <label key={opt}>
            <input
              type="radio"
              name={q.id}
              value={opt}
              onChange={() => { setOtherSelected(false); onChange(opt); }}
            />
            {opt}
          </label>
        ))}
        {q.allow_other && (
          <label>
            <input
              type="radio"
              name={q.id}
              value="other"
              onChange={() => setOtherSelected(true)}
            />
            Other:
            {otherSelected && (
              <input
                type="text"
                placeholder="Specify…"
                onChange={(e) => onChange(e.target.value)}
              />
            )}
          </label>
        )}
      </div>
    );
  }

  return <input type="text" onChange={(e) => onChange(e.target.value)} />;
}

function ExtractionPreferencesForm({
  questions,
  onSubmit,
}: {
  questions: Question[];
  onSubmit: (result: { answers: Record<string, string> }) => void;
}) {
  const answers = useRef<Record<string, string>>({});

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit({ answers: answers.current });
      }}
    >
      {questions.map((q) => (
        <div key={q.id}>
          <label>{q.question}</label>
          <QuestionField q={q} onChange={(val) => { answers.current[q.id] = val; }} />
        </div>
      ))}
      <button type="submit">Continue</button>
    </form>
  );
}

// ---------------------------------------------------------------------------
// QuestionField tests
// ---------------------------------------------------------------------------

describe("QuestionField — yes_no", () => {
  const q: Question = { id: "table_scope", type: "yes_no", question: "Is this a group table?" };

  test("clicking Yes calls onChange with 'yes'", () => {
    const onChange = jest.fn();
    render(<QuestionField q={q} onChange={onChange} />);
    fireEvent.click(screen.getByText("Yes"));
    expect(onChange).toHaveBeenCalledWith("yes");
  });

  test("clicking No calls onChange with 'no'", () => {
    const onChange = jest.fn();
    render(<QuestionField q={q} onChange={onChange} />);
    fireEvent.click(screen.getByText("No"));
    expect(onChange).toHaveBeenCalledWith("no");
  });
});

describe("QuestionField — text", () => {
  const q: Question = { id: "notes", type: "text", question: "Any notes?" };

  test("typing calls onChange with the typed value", () => {
    const onChange = jest.fn();
    render(<QuestionField q={q} onChange={onChange} />);
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "use group rates" } });
    expect(onChange).toHaveBeenCalledWith("use group rates");
  });
});

describe("QuestionField — multiple_choice", () => {
  const q: Question = {
    id: "rate_types",
    type: "multiple_choice",
    question: "What type of rates?",
    options: ["Term Life", "Whole Life"],
    allow_other: false,
  };

  test("selecting a radio calls onChange with that option", () => {
    const onChange = jest.fn();
    render(<QuestionField q={q} onChange={onChange} />);
    fireEvent.click(screen.getByLabelText("Term Life"));
    expect(onChange).toHaveBeenCalledWith("Term Life");
  });

  test("allow_other=false renders no Other option", () => {
    render(<QuestionField q={q} onChange={jest.fn()} />);
    expect(screen.queryByText(/Other/)).toBeNull();
  });
});

describe("QuestionField — multiple_choice with allow_other", () => {
  const q: Question = {
    id: "rate_types",
    type: "multiple_choice",
    question: "What type of rates?",
    options: ["Term Life"],
    allow_other: true,
  };

  test("selecting Other radio reveals the free-text input", () => {
    render(<QuestionField q={q} onChange={jest.fn()} />);
    fireEvent.click(screen.getByDisplayValue("other"));
    expect(screen.getByPlaceholderText("Specify…")).toBeTruthy();
  });

  test("typing in the free-text input calls onChange with the custom value", () => {
    const onChange = jest.fn();
    render(<QuestionField q={q} onChange={onChange} />);
    fireEvent.click(screen.getByDisplayValue("other"));
    fireEvent.change(screen.getByPlaceholderText("Specify…"), {
      target: { value: "Group Credit Life" },
    });
    expect(onChange).toHaveBeenLastCalledWith("Group Credit Life");
  });
});

// ---------------------------------------------------------------------------
// ExtractionPreferencesForm tests
// ---------------------------------------------------------------------------

describe("ExtractionPreferencesForm — full form submit", () => {
  const questions: Question[] = [
    { id: "rate_types",        type: "multiple_choice", question: "What type of rates?", options: ["Term Life", "Whole Life"], allow_other: false },
    { id: "table_scope",       type: "yes_no",          question: "Is this a group table?" },
    { id: "include_modifiers", type: "yes_no",          question: "Extract modifiers?" },
    { id: "notes",             type: "text",            question: "Any notes?" },
  ];

  test("filling all four questions and clicking Continue calls onSubmit with all answers", () => {
    const onSubmit = jest.fn();
    render(<ExtractionPreferencesForm questions={questions} onSubmit={onSubmit} />);

    // rate_types: select "Term Life" radio
    fireEvent.click(screen.getByLabelText("Term Life"));
    // table_scope yes_no: click "Yes" (first Yes button)
    fireEvent.click(screen.getAllByText("Yes")[0]);
    // include_modifiers yes_no: click "No" (second No button)
    fireEvent.click(screen.getAllByText("No")[1]);
    // notes text
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "some note" } });
    fireEvent.click(screen.getByText("Continue"));

    expect(onSubmit).toHaveBeenCalledWith({
      answers: {
        rate_types: "Term Life",
        table_scope: "yes",
        include_modifiers: "no",
        notes: "some note",
      },
    });
  });
});

describe("ExtractionPreferencesForm — empty submit", () => {
  const questions: Question[] = [
    { id: "rate_types", type: "multiple_choice", question: "What type?", options: ["Term Life"] },
    { id: "notes",      type: "text",            question: "Notes?" },
  ];

  test("clicking Continue without filling any fields calls onSubmit with empty answers", () => {
    const onSubmit = jest.fn();
    render(<ExtractionPreferencesForm questions={questions} onSubmit={onSubmit} />);
    fireEvent.click(screen.getByText("Continue"));
    expect(onSubmit).toHaveBeenCalledWith({ answers: {} });
  });
});
