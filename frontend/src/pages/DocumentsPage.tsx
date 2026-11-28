import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, FileText, Loader2, Search, Trash2 } from "lucide-react";
import type { DocumentRecord } from "../types/api";
import { ConfirmModal } from "../components/ConfirmModal";
import { formatBytes } from "../components/DocumentUploadCard";
import { EmptyState } from "../components/EmptyState";
import { formatDateTime } from "../components/RecentHistoryPanel";

interface DocumentsPageProps {
  documents: DocumentRecord[];
  activeDocument: DocumentRecord | null;
  loading: boolean;
  deletingId: string | null;
  onSelectDocument: (doc: DocumentRecord) => void;
  onDeleteDocument: (doc: DocumentRecord) => Promise<void>;
}

export function DocumentsPage({
  documents,
  activeDocument,
  loading,
  deletingId,
  onSelectDocument,
  onDeleteDocument,
}: DocumentsPageProps) {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [docToDelete, setDocToDelete] = useState<DocumentRecord | null>(null);

  const filtered = documents.filter((doc) =>
    doc.original_filename.toLowerCase().includes(search.trim().toLowerCase())
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            Uploaded Documents
          </h2>
          <p className="text-xs text-slate-500">
            Manage indexed PDF documents stored in MongoDB and Qdrant
          </p>
        </div>
        <div className="relative w-full sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            placeholder="Filter documents..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white p-12">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
        </div>
      ) : documents.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<FileText className="h-6 w-6" />}
            title="No Documents Yet"
            description="Upload a PDF from the Dashboard to start asking questions."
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
            title="No Matching Documents"
            description="No uploaded PDF filenames matched your search query."
          />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((doc) => {
            const isActive = activeDocument?.document_id === doc.document_id;
            return (
              <div
                key={doc.document_id}
                className={`flex flex-col justify-between rounded-2xl border bg-white p-5 shadow-sm transition ${
                  isActive
                    ? "border-indigo-300 ring-2 ring-indigo-500/15"
                    : "border-slate-200"
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                      <FileText className="h-4 w-4" />
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        doc.processing_status === "ready"
                          ? "bg-emerald-50 text-emerald-700"
                          : doc.processing_status === "processing"
                            ? "bg-amber-50 text-amber-700"
                            : "bg-rose-50 text-rose-700"
                      }`}
                    >
                      {doc.processing_status}
                    </span>
                  </div>
                  <h3 className="mt-3 truncate text-sm font-semibold text-slate-900">
                    {doc.original_filename}
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    {formatBytes(doc.file_size)} • {doc.page_count} pages •{" "}
                    {doc.chunk_count} chunks
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Uploaded {formatDateTime(doc.upload_timestamp)}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => {
                      onSelectDocument(doc);
                      navigate("/");
                    }}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      isActive
                        ? "bg-indigo-50 text-indigo-700"
                        : "bg-indigo-600 text-white hover:bg-indigo-700"
                    }`}
                  >
                    {isActive && <CheckCircle2 className="h-3.5 w-3.5" />}
                    {isActive ? "Active in Dashboard" : "Select & Query"}
                  </button>
                  <button
                    type="button"
                    disabled={deletingId === doc.document_id}
                    onClick={() => setDocToDelete(doc)}
                    className="rounded-lg border border-slate-200 p-2 text-slate-500 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50"
                    title="Delete document"
                  >
                    {deletingId === doc.document_id ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Trash2 className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <ConfirmModal
        open={docToDelete !== null}
        title="Delete PDF Document?"
        description={
          docToDelete
            ? `Remove "${docToDelete.original_filename}" from MongoDB, local storage, and Qdrant vector index?`
            : ""
        }
        confirmLabel="Delete Document"
        busy={deletingId !== null}
        onCancel={() => setDocToDelete(null)}
        onConfirm={async () => {
          if (!docToDelete) return;
          await onDeleteDocument(docToDelete);
          setDocToDelete(null);
        }}
      />
    </div>
  );
}
