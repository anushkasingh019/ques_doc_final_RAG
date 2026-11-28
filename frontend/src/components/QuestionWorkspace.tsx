import { type KeyboardEvent, useState } from "react";
import { Hash, Loader2, MessageSquare, Send } from "lucide-react";
import type { DocumentRecord } from "../types/api";

interface QuestionWorkspaceProps {
  activeDocument: DocumentRecord | null;
  loading: boolean;
  onAskByNumber: (questionNumber: number) => void;
  onAskFreeText: (question: string) => void;
}

export function QuestionWorkspace({
  activeDocument,
  loading,
  onAskByNumber,
  onAskFreeText,
}: QuestionWorkspaceProps) {
  const [questionNumberInput, setQuestionNumberInput] = useState("");
  const [numberError, setNumberError] = useState<string | null>(null);
  const [freeTextInput, setFreeTextInput] = useState("");
  const [freeTextError, setFreeTextError] = useState<string | null>(null);

  const isDocumentReady =
    activeDocument !== null && activeDocument.processing_status === "ready";
  const disabled = loading || !isDocumentReady;

  const handleNumberSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setNumberError(null);
    const parsed = Number(questionNumberInput.trim());
    if (!Number.isInteger(parsed) || parsed <= 0) {
      setNumberError("Please enter a valid positive whole number (e.g., 1, 5).");
      return;
    }
    onAskByNumber(parsed);
  };

  const submitFreeText = () => {
    setFreeTextError(null);
    const trimmed = freeTextInput.trim();
    if (!trimmed) {
      setFreeTextError("Please enter a question about your document.");
      return;
    }
    onAskFreeText(trimmed);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!disabled) {
        submitFreeText();
      }
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Ask Your Document
          </h2>
          <p className="text-xs text-slate-500">
            Choose question-number lookup or ask any free-text question
          </p>
        </div>
        {!activeDocument ? (
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-500">
            No PDF selected
          </span>
        ) : activeDocument.processing_status === "processing" ? (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-700">
            <Loader2 className="h-3 w-3 animate-spin" />
            Processing document...
          </span>
        ) : activeDocument.processing_status === "failed" ? (
          <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700">
            Document indexing failed
          </span>
        ) : (
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700">
            Ready: {activeDocument.original_filename}
          </span>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        {/* Mode 1: Ask by Question Number */}
        <form
          onSubmit={handleNumberSubmit}
          className="flex flex-col justify-between rounded-xl border border-indigo-100 bg-indigo-50/40 p-4 lg:col-span-5"
        >
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-700">
              <Hash className="h-3.5 w-3.5" />
              Mode 1: Question Number
            </div>
            <label
              htmlFor="question-number-input"
              className="mt-2.5 block text-sm font-medium text-slate-800"
            >
              Enter Question Number
            </label>
            <p className="mt-0.5 text-xs text-slate-500">
              Automatically extracts formats like Q5., Q.5), Question No. 5, or 5.
            </p>
            <input
              id="question-number-input"
              type="number"
              min={1}
              step={1}
              inputMode="numeric"
              placeholder="e.g. 5"
              value={questionNumberInput}
              disabled={disabled}
              onChange={(e) => {
                setQuestionNumberInput(e.target.value);
                setNumberError(null);
              }}
              className="mt-2.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:bg-slate-100"
            />
            {numberError && (
              <p className="mt-1.5 text-xs text-rose-600">{numberError}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={disabled}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Searching & Answering...
              </>
            ) : (
              <>
                <Hash className="h-3.5 w-3.5" />
                Find and Answer Question
              </>
            )}
          </button>
        </form>

        {/* Mode 2: Ask Anything */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitFreeText();
          }}
          className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4 lg:col-span-7"
        >
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-700">
              <MessageSquare className="h-3.5 w-3.5 text-indigo-600" />
              Mode 2: Ask Anything
            </div>
            <label
              htmlFor="free-text-question"
              className="mt-2.5 block text-sm font-medium text-slate-800"
            >
              Ask a Question
            </label>
            <textarea
              id="free-text-question"
              rows={3}
              placeholder="Ask anything about your document..."
              value={freeTextInput}
              disabled={disabled}
              onKeyDown={handleKeyDown}
              onChange={(e) => {
                setFreeTextInput(e.target.value);
                setFreeTextError(null);
              }}
              className="mt-2 w-full resize-y rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:bg-slate-100"
            />
            {freeTextError && (
              <p className="mt-1 text-xs text-rose-600">{freeTextError}</p>
            )}
          </div>

          <div className="mt-3 flex items-center justify-between gap-3">
            <span className="text-[11px] text-slate-400">
              Press Enter to submit, Shift+Enter for new line
            </span>
            <button
              type="submit"
              disabled={disabled}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <Send className="h-3.5 w-3.5" />
                  Ask Question
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
