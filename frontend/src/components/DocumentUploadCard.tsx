import { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  Trash2,
  UploadCloud,
} from "lucide-react";
import type { DocumentRecord } from "../types/api";

interface DocumentUploadCardProps {
  documents: DocumentRecord[];
  activeDocument: DocumentRecord | null;
  uploading: boolean;
  uploadProgress: number;
  uploadError: string | null;
  uploadSuccess: string | null;
  onUploadFile: (file: File) => void;
  onSelectDocument: (doc: DocumentRecord) => void;
  onDeleteDocument: (doc: DocumentRecord) => void;
  deletingId: string | null;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function DocumentUploadCard({
  documents,
  activeDocument,
  uploading,
  uploadProgress,
  uploadError,
  uploadSuccess,
  onUploadFile,
  onSelectDocument,
  onDeleteDocument,
  deletingId,
}: DocumentUploadCardProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [localValidationError, setLocalValidationError] = useState<string | null>(
    null
  );

  const handleSelectedFile = (file: File | undefined) => {
    setLocalValidationError(null);
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setLocalValidationError("Only PDF files (.pdf) are supported.");
      return;
    }
    if (file.size === 0) {
      setLocalValidationError("The selected PDF file is empty.");
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setLocalValidationError("PDF file exceeds the 25 MB upload limit.");
      return;
    }
    onUploadFile(file);
  };

  const displayError = localValidationError || uploadError;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Document Workspace
          </h2>
          <p className="text-xs text-slate-500">
            Upload a PDF to index with Qdrant and query via NVIDIA LLM
          </p>
        </div>
        {documents.length > 0 && (
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
            {documents.length} PDF{documents.length === 1 ? "" : "s"}
          </span>
        )}
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleSelectedFile(e.dataTransfer.files[0]);
        }}
        className={`rounded-xl border-2 border-dashed p-5 text-center transition ${
          dragging
            ? "border-indigo-500 bg-indigo-50/70"
            : "border-slate-200 bg-slate-50/60 hover:border-indigo-300"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(e) => {
            handleSelectedFile(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <UploadCloud className="mx-auto h-8 w-8 text-indigo-500" />
        <p className="mt-2 text-sm font-medium text-slate-800">
          Drag and drop your PDF here
        </p>
        <p className="mt-0.5 text-xs text-slate-500">
          PDF files up to 25 MB with extractable text
        </p>
        <button
          type="button"
          disabled={uploading}
          onClick={() => inputRef.current?.click()}
          className="mt-3 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {uploading ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Processing PDF...
            </>
          ) : (
            <>
              <UploadCloud className="h-3.5 w-3.5" />
              {activeDocument ? "Replace / Upload New PDF" : "Browse Files"}
            </>
          )}
        </button>

        {uploading && (
          <div className="mt-4">
            <div className="flex justify-between text-xs text-slate-600">
              <span>Uploading & indexing chunks...</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-indigo-600 transition-all duration-200"
                style={{ width: `${Math.max(uploadProgress, 12)}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {displayError && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{displayError}</span>
        </div>
      )}

      {uploadSuccess && !displayError && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs text-emerald-700">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{uploadSuccess}</span>
        </div>
      )}

      {activeDocument && (
        <div className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50/60 p-3.5">
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-start gap-2.5">
              <div className="mt-0.5 rounded-lg bg-indigo-100 p-2 text-indigo-600">
                <FileText className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600">
                    Active Document
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      activeDocument.processing_status === "ready"
                        ? "bg-emerald-100 text-emerald-700"
                        : activeDocument.processing_status === "processing"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-rose-100 text-rose-700"
                    }`}
                  >
                    {activeDocument.processing_status}
                  </span>
                </div>
                <p className="truncate text-sm font-semibold text-slate-900">
                  {activeDocument.original_filename}
                </p>
                <p className="text-xs text-slate-600">
                  {formatBytes(activeDocument.file_size)} •{" "}
                  {activeDocument.page_count} page
                  {activeDocument.page_count === 1 ? "" : "s"} •{" "}
                  {activeDocument.chunk_count} chunks
                </p>
              </div>
            </div>
            <button
              type="button"
              disabled={deletingId === activeDocument.document_id}
              onClick={() => onDeleteDocument(activeDocument)}
              title="Remove active document"
              className="rounded-lg border border-rose-200 bg-white p-2 text-rose-600 transition hover:bg-rose-50 disabled:opacity-50"
            >
              {deletingId === activeDocument.document_id ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Trash2 className="h-4 w-4" />
              )}
            </button>
          </div>
        </div>
      )}

      {documents.length > 1 && (
        <div className="mt-4">
          <label className="mb-1.5 block text-xs font-medium text-slate-600">
            Switch Active Document
          </label>
          <select
            value={activeDocument?.document_id || ""}
            onChange={(e) => {
              const found = documents.find(
                (d) => d.document_id === e.target.value
              );
              if (found) onSelectDocument(found);
            }}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          >
            {documents.map((doc) => (
              <option key={doc.document_id} value={doc.document_id}>
                {doc.original_filename} ({doc.page_count} pages,{" "}
                {doc.processing_status})
              </option>
            ))}
          </select>
        </div>
      )}
    </section>
  );
}
