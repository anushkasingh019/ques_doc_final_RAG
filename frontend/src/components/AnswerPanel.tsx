import { useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  AlertTriangle,
  BookOpen,
  Check,
  Copy,
  FileSearch,
  HelpCircle,
  Loader2,
  Sparkles,
} from "lucide-react";
import type { AskResponse } from "../types/api";
import { EmptyState } from "./EmptyState";

interface AnswerPanelProps {
  response: AskResponse | null;
  loading: boolean;
  error: string | null;
  hasDocument: boolean;
  isProcessingDoc: boolean;
  onConfirmCandidate: (questionNumber: number, candidateIndex: number) => void;
}

export function AnswerPanel({
  response,
  loading,
  error,
  hasDocument,
  isProcessingDoc,
  onConfirmCandidate,
}: AnswerPanelProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!response?.answer) return;
    try {
      await navigator.clipboard.writeText(response.answer);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  if (loading) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Loader2 className="h-5 w-5 animate-spin" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Retrieving passages and generating grounded answer...
            </h3>
            <p className="text-xs text-slate-500">
              Querying Qdrant vectors and invoking NVIDIA language model
            </p>
          </div>
        </div>
        <div className="mt-5 space-y-3">
          <div className="h-4 w-3/4 animate-pulse rounded bg-slate-100" />
          <div className="h-4 w-full animate-pulse rounded bg-slate-100" />
          <div className="h-4 w-5/6 animate-pulse rounded bg-slate-100" />
          <div className="h-4 w-2/3 animate-pulse rounded bg-slate-100" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="rounded-2xl border border-rose-200 bg-rose-50/70 p-6 shadow-sm">
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <div>
            <h3 className="text-sm font-semibold text-rose-900">
              Unable to Complete Request
            </h3>
            <p className="mt-1 text-sm leading-relaxed text-rose-700">
              {error}
            </p>
          </div>
        </div>
      </section>
    );
  }

  if (!response) {
    if (!hasDocument) {
      return (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<FileSearch className="h-6 w-6" />}
            title="No Document Uploaded"
            description="Upload a PDF document in the workspace panel to extract numbered questions and ask anything grounded in its content."
          />
        </section>
      );
    }
    if (isProcessingDoc) {
      return (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<Loader2 className="h-6 w-6 animate-spin" />}
            title="Document Processing in Progress"
            description="Extracting PDF pages, splitting chunks, and indexing vector embeddings in Qdrant."
          />
        </section>
      );
    }
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No Questions Asked Yet"
          description="Enter a question number (such as 5) or type a free-text question above to retrieve evidence-grounded answers."
        />
      </section>
    );
  }

  if (response.status === "ambiguous" && response.candidates.length > 0) {
    return (
      <section className="rounded-2xl border border-amber-200 bg-amber-50/60 p-6 shadow-sm">
        <div className="flex items-start gap-3">
          <HelpCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div className="w-full">
            <h3 className="text-sm font-semibold text-amber-950">
              Multiple Matches Found for Question {response.requested_question_number}
            </h3>
            <p className="mt-1 text-xs text-amber-800">
              {response.message ||
                "Select the exact question from the document that you want answered."}
            </p>
            <div className="mt-4 space-y-2.5">
              {response.candidates.map((cand) => (
                <button
                  key={cand.candidate_index}
                  type="button"
                  onClick={() =>
                    onConfirmCandidate(
                      cand.question_number,
                      cand.candidate_index
                    )
                  }
                  className="w-full rounded-xl border border-amber-200 bg-white p-3.5 text-left transition hover:border-indigo-400 hover:shadow-xs"
                >
                  <div className="flex items-center justify-between text-xs font-semibold text-indigo-700">
                    <span>Marker: {cand.marker}</span>
                    {cand.page_number !== null && (
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-slate-600">
                        Page {cand.page_number}
                      </span>
                    )}
                  </div>
                  <p className="mt-1.5 text-sm text-slate-800">
                    {cand.question_text}
                  </p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
    );
  }

  const distinctPages = Array.from(
    new Set(
      response.sources
        .map((s) => s.page_number)
        .filter((p): p is number => p !== null)
    )
  ).sort((a, b) => a - b);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-100 px-6 py-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700">
              {response.question_mode === "question_number"
                ? `Question #${response.requested_question_number}`
                : "Free-Text Query"}
            </span>
            <span className="text-xs font-medium text-slate-500">
              Source: {response.document_filename}
            </span>
            {distinctPages.length > 0 && (
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                Page{distinctPages.length > 1 ? "s" : ""}{" "}
                {distinctPages.join(", ")}
              </span>
            )}
          </div>

          {response.answer && (
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
            >
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                  Copied
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  Copy Answer
                </>
              )}
            </button>
          )}
        </div>

        {response.detected_question_text ? (
          <div className="mt-3 rounded-xl border border-indigo-100 bg-indigo-50/50 p-3.5">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600">
              Detected Question in Document
            </p>
            <p className="mt-1 text-sm font-medium text-slate-900">
              {response.detected_question_text}
            </p>
          </div>
        ) : (
          <p className="mt-2.5 text-sm font-semibold text-slate-900">
            {response.user_question}
          </p>
        )}
      </div>

      {/* Generated Answer */}
      <div className="px-6 py-5">
        <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Generated Answer
        </h3>
        <div className="prose-answer text-sm">
          <ReactMarkdown>{response.answer || ""}</ReactMarkdown>
        </div>
      </div>

      {/* Separated Source Evidence */}
      <div className="border-t border-slate-200 bg-slate-50/80 px-6 py-4 rounded-b-2xl">
        <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-600">
          <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
          Retrieved Source Evidence ({response.sources.length})
        </div>

        {response.sources.length === 0 ? (
          <p className="text-xs text-slate-500">
            No supporting chunks were retrieved from the vector index.
          </p>
        ) : (
          <div className="grid gap-2.5 sm:grid-cols-1">
            {response.sources.map((src, idx) => (
              <div
                key={`${src.document_id}-${src.chunk_index ?? idx}-${idx}`}
                className="rounded-xl border border-slate-200 bg-white p-3.5"
              >
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-slate-700">
                    Excerpt #{idx + 1} • {src.document_filename}
                  </span>
                  <div className="flex items-center gap-2">
                    {src.page_number !== null && (
                      <span className="rounded-md bg-indigo-50 px-2 py-0.5 font-medium text-indigo-700">
                        Page {src.page_number}
                      </span>
                    )}
                    {src.score !== null && (
                      <span className="text-[11px] text-slate-400">
                        Score: {src.score.toFixed(3)}
                      </span>
                    )}
                  </div>
                </div>
                <p className="text-xs leading-relaxed text-slate-600">
                  {src.excerpt}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
