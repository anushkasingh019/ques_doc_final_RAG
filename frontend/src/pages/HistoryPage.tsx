import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowUpRight,
  Clock,
  Hash,
  Loader2,
  MessageSquare,
  Search,
  Trash2,
} from "lucide-react";
import type { HistoryItem } from "../types/api";
import { ConfirmModal } from "../components/ConfirmModal";
import { EmptyState } from "../components/EmptyState";
import { formatDateTime } from "../components/RecentHistoryPanel";

interface HistoryPageProps {
  items: HistoryItem[];
  loading: boolean;
  onSelectHistory: (item: HistoryItem) => void;
  onClearHistory: () => Promise<void>;
}

export function HistoryPage({
  items,
  loading,
  onSelectHistory,
  onClearHistory,
}: HistoryPageProps) {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [clearModalOpen, setClearModalOpen] = useState(false);
  const [clearing, setClearing] = useState(false);

  const query = search.trim().toLowerCase();
  const filtered = items.filter(
    (item) =>
      !query ||
      item.user_question.toLowerCase().includes(query) ||
      (item.detected_question_text || "").toLowerCase().includes(query) ||
      item.generated_answer.toLowerCase().includes(query) ||
      item.document_filename.toLowerCase().includes(query)
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            Question & Answer History
          </h2>
          <p className="text-xs text-slate-500">
            Browse previous interactions stored in MongoDB Atlas
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search questions or answers..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>
          {items.length > 0 && (
            <button
              type="button"
              onClick={() => setClearModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear All
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white p-12">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<Clock className="h-6 w-6" />}
            title="No Questions Asked Yet"
            description="Ask a question on the Dashboard to persist your first Q&A interaction in MongoDB."
            action={
              <button
                type="button"
                onClick={() => navigate("/")}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                Go to Dashboard
              </button>
            }
          />
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<Search className="h-6 w-6" />}
            title="No Search Results"
            description="No saved interactions matched your filter."
          />
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <div
              key={item.interaction_id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-200"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 font-semibold text-indigo-700">
                    {item.question_mode === "question_number" ? (
                      <>
                        <Hash className="h-3 w-3" />
                        Question #{item.requested_question_number}
                      </>
                    ) : (
                      <>
                        <MessageSquare className="h-3 w-3" />
                        Free-Text
                      </>
                    )}
                  </span>
                  <span className="font-medium text-slate-600">
                    {item.document_filename}
                  </span>
                </div>
                <span className="text-xs text-slate-400">
                  {formatDateTime(item.created_at)}
                </span>
              </div>

              <h3 className="mt-2.5 text-sm font-semibold text-slate-900">
                {item.detected_question_text || item.user_question}
              </h3>
              <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-slate-600">
                {item.generated_answer}
              </p>

              <div className="mt-3 flex justify-end">
                <button
                  type="button"
                  onClick={() => {
                    onSelectHistory(item);
                    navigate("/");
                  }}
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-indigo-50 hover:text-indigo-700"
                >
                  View Full Answer
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmModal
        open={clearModalOpen}
        title="Clear All Q&A History?"
        description="This permanently removes all saved question-and-answer records from MongoDB."
        confirmLabel="Clear History"
        busy={clearing}
        onCancel={() => setClearModalOpen(false)}
        onConfirm={async () => {
          setClearing(true);
          try {
            await onClearHistory();
            setClearModalOpen(false);
          } finally {
            setClearing(false);
          }
        }}
      />
    </div>
  );
}
