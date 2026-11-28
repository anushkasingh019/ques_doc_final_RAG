import { Clock, Hash, MessageSquare, Trash2 } from "lucide-react";
import type { HistoryItem } from "../types/api";
import { EmptyState } from "./EmptyState";

interface RecentHistoryPanelProps {
  items: HistoryItem[];
  loading: boolean;
  selectedId?: string | null;
  onSelectHistory: (item: HistoryItem) => void;
  onRequestClear: () => void;
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function RecentHistoryPanel({
  items,
  loading,
  selectedId,
  onSelectHistory,
  onRequestClear,
}: RecentHistoryPanelProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Recent History
          </h2>
          <p className="text-xs text-slate-500">
            Saved questions and answers from MongoDB
          </p>
        </div>
        {items.length > 0 && (
          <button
            type="button"
            onClick={onRequestClear}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700"
          >
            <Trash2 className="h-3 w-3" />
            Clear
          </button>
        )}
      </div>

      {loading ? (
        <div className="space-y-2.5">
          {[1, 2, 3].map((n) => (
            <div
              key={n}
              className="h-16 animate-pulse rounded-xl bg-slate-100"
            />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={<Clock className="h-5 w-5" />}
          title="No Saved History"
          description="Your recent questions and document-grounded answers will appear here."
        />
      ) : (
        <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
          {items.map((item) => {
            const isSelected = selectedId === item.interaction_id;
            const title =
              item.question_mode === "question_number" &&
              item.requested_question_number !== null
                ? `Q${item.requested_question_number}: ${item.detected_question_text || item.user_question}`
                : item.user_question;

            return (
              <button
                key={item.interaction_id}
                type="button"
                onClick={() => onSelectHistory(item)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  isSelected
                    ? "border-indigo-300 bg-indigo-50/70"
                    : "border-slate-200 bg-white hover:border-indigo-200 hover:bg-slate-50/80"
                }`}
              >
                <div className="flex items-center justify-between gap-2 text-[11px] text-slate-500">
                  <span className="inline-flex items-center gap-1 font-medium text-indigo-600">
                    {item.question_mode === "question_number" ? (
                      <Hash className="h-3 w-3" />
                    ) : (
                      <MessageSquare className="h-3 w-3" />
                    )}
                    {item.document_filename}
                  </span>
                  <span className="shrink-0">
                    {formatDateTime(item.created_at)}
                  </span>
                </div>
                <p className="mt-1 line-clamp-1 text-xs font-semibold text-slate-900">
                  {title}
                </p>
                <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                  {item.generated_answer}
                </p>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
