import { useState } from "react";
import { ServerCrash } from "lucide-react";
import type {
  AskResponse,
  DocumentRecord,
  HistoryItem,
} from "../types/api";
import { AnswerPanel } from "../components/AnswerPanel";
import { ConfirmModal } from "../components/ConfirmModal";
import { DocumentUploadCard } from "../components/DocumentUploadCard";
import { EmptyState } from "../components/EmptyState";
import { QuestionWorkspace } from "../components/QuestionWorkspace";
import { RecentHistoryPanel } from "../components/RecentHistoryPanel";

interface DashboardPageProps {
  backendConnected: boolean;
  documents: DocumentRecord[];
  activeDocument: DocumentRecord | null;
  uploading: boolean;
  uploadProgress: number;
  uploadError: string | null;
  uploadSuccess: string | null;
  deletingId: string | null;
  qaLoading: boolean;
  qaError: string | null;
  currentAnswer: AskResponse | null;
  historyItems: HistoryItem[];
  historyLoading: boolean;
  onUploadFile: (file: File) => void;
  onSelectDocument: (doc: DocumentRecord) => void;
  onDeleteDocument: (doc: DocumentRecord) => void;
  onAskByNumber: (questionNumber: number, candidateIndex?: number) => void;
  onAskFreeText: (question: string) => void;
  onSelectHistory: (item: HistoryItem) => void;
  onClearHistory: () => Promise<void>;
  onRetryConnection: () => void;
}

export function DashboardPage({
  backendConnected,
  documents,
  activeDocument,
  uploading,
  uploadProgress,
  uploadError,
  uploadSuccess,
  deletingId,
  qaLoading,
  qaError,
  currentAnswer,
  historyItems,
  historyLoading,
  onUploadFile,
  onSelectDocument,
  onDeleteDocument,
  onAskByNumber,
  onAskFreeText,
  onSelectHistory,
  onClearHistory,
  onRetryConnection,
}: DashboardPageProps) {
  const [clearModalOpen, setClearModalOpen] = useState(false);
  const [clearing, setClearing] = useState(false);

  if (!backendConnected) {
    return (
      <div className="mx-auto max-w-2xl py-10">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <EmptyState
            icon={<ServerCrash className="h-6 w-6 text-rose-600" />}
            title="Backend Unavailable"
            description="DocuMind AI cannot reach the FastAPI backend. Start the backend server and verify VITE_API_BASE_URL, then retry."
            action={
              <button
                type="button"
                onClick={onRetryConnection}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                Retry Connection
              </button>
            }
          />
        </div>
      </div>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="space-y-6 lg:col-span-4">
        <DocumentUploadCard
          documents={documents}
          activeDocument={activeDocument}
          uploading={uploading}
          uploadProgress={uploadProgress}
          uploadError={uploadError}
          uploadSuccess={uploadSuccess}
          onUploadFile={onUploadFile}
          onSelectDocument={onSelectDocument}
          onDeleteDocument={onDeleteDocument}
          deletingId={deletingId}
        />

        <RecentHistoryPanel
          items={historyItems.slice(0, 12)}
          loading={historyLoading}
          selectedId={currentAnswer?.interaction_id}
          onSelectHistory={onSelectHistory}
          onRequestClear={() => setClearModalOpen(true)}
        />
      </div>

      <div className="space-y-6 lg:col-span-8">
        <QuestionWorkspace
          activeDocument={activeDocument}
          loading={qaLoading}
          onAskByNumber={(num) => onAskByNumber(num)}
          onAskFreeText={onAskFreeText}
        />

        <AnswerPanel
          response={currentAnswer}
          loading={qaLoading}
          error={qaError}
          hasDocument={activeDocument !== null}
          isProcessingDoc={activeDocument?.processing_status === "processing"}
          onConfirmCandidate={(num, idx) => onAskByNumber(num, idx)}
        />
      </div>

      <ConfirmModal
        open={clearModalOpen}
        title="Clear Question History?"
        description="This will permanently delete all saved questions and answers from MongoDB. Uploaded PDFs will remain indexed."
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
