import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { DashboardPage } from "./pages/DashboardPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { HistoryPage } from "./pages/HistoryPage";
import {
  askByQuestionNumber,
  askFreeTextQuestion,
  clearHistory,
  deleteDocument,
  extractErrorMessage,
  fetchHealth,
  listDocuments,
  listHistory,
  uploadPdfDocument,
} from "./services/api";
import type {
  AskResponse,
  DocumentRecord,
  HealthResponse,
  HistoryItem,
} from "./types/api";

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendConnected, setBackendConnected] = useState(true);
  const [checkingHealth, setCheckingHealth] = useState(false);

  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [docsLoading, setDocsLoading] = useState(true);
  const [activeDocument, setActiveDocument] = useState<DocumentRecord | null>(
    null
  );

  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [qaLoading, setQaLoading] = useState(false);
  const [qaError, setQaError] = useState<string | null>(null);
  const [currentAnswer, setCurrentAnswer] = useState<AskResponse | null>(null);

  const [historyItems, setHistoryItems] = useState<HistoryItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);

  const refreshAll = useCallback(async () => {
    setCheckingHealth(true);
    try {
      const healthData = await fetchHealth();
      setHealth(healthData);
      setBackendConnected(true);

      setDocsLoading(true);
      setHistoryLoading(true);

      const [docsRes, histRes] = await Promise.allSettled([
        listDocuments(),
        listHistory(),
      ]);

      if (docsRes.status === "fulfilled") {
        setDocuments(docsRes.value.documents);
        setActiveDocument((prev) => {
          if (prev) {
            const updated = docsRes.value.documents.find(
              (d) => d.document_id === prev.document_id
            );
            if (updated) return updated;
          }
          return docsRes.value.documents[0] || null;
        });
      } else {
        setUploadError(extractErrorMessage(docsRes.reason));
      }

      if (histRes.status === "fulfilled") {
        setHistoryItems(histRes.value.items);
      }
    } catch {
      setBackendConnected(false);
      setHealth(null);
    } finally {
      setCheckingHealth(false);
      setDocsLoading(false);
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const handleUploadFile = async (file: File) => {
    setUploading(true);
    setUploadProgress(0);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const res = await uploadPdfDocument(file, setUploadProgress);
      setUploadSuccess(res.message);
      setActiveDocument(res.document);
      setDocuments((prev) => {
        const withoutSame = prev.filter(
          (d) => d.document_id !== res.document.document_id
        );
        return [res.document, ...withoutSame];
      });
    } catch (err) {
      setUploadError(extractErrorMessage(err));
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDeleteDocument = async (doc: DocumentRecord) => {
    setDeletingId(doc.document_id);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const res = await deleteDocument(doc.document_id);
      setDocuments((prev) => {
        const next = prev.filter((d) => d.document_id !== doc.document_id);
        setActiveDocument((curr) =>
          curr?.document_id === doc.document_id ? next[0] || null : curr
        );
        return next;
      });
      if (currentAnswer?.document_id === doc.document_id) {
        setCurrentAnswer(null);
      }
      setUploadSuccess(res.message);
    } catch (err) {
      setUploadError(extractErrorMessage(err));
    } finally {
      setDeletingId(null);
    }
  };

  const handleAskFreeText = async (question: string) => {
    if (!activeDocument) return;
    setQaLoading(true);
    setQaError(null);

    try {
      const res = await askFreeTextQuestion(
        activeDocument.document_id,
        question
      );
      setCurrentAnswer(res);
      const hist = await listHistory();
      setHistoryItems(hist.items);
    } catch (err) {
      setQaError(extractErrorMessage(err));
    } finally {
      setQaLoading(false);
    }
  };

  const handleAskByNumber = async (
    questionNumber: number,
    candidateIndex?: number
  ) => {
    if (!activeDocument) return;
    setQaLoading(true);
    setQaError(null);

    try {
      const res = await askByQuestionNumber(
        activeDocument.document_id,
        questionNumber,
        candidateIndex
      );
      setCurrentAnswer(res);
      if (res.status === "answered") {
        const hist = await listHistory();
        setHistoryItems(hist.items);
      }
    } catch (err) {
      setQaError(extractErrorMessage(err));
    } finally {
      setQaLoading(false);
    }
  };

  const handleSelectHistory = (item: HistoryItem) => {
    setQaError(null);
    setCurrentAnswer({
      status: "answered",
      interaction_id: item.interaction_id,
      document_id: item.document_id,
      document_filename: item.document_filename,
      question_mode: item.question_mode,
      requested_question_number: item.requested_question_number,
      detected_question_text: item.detected_question_text,
      user_question: item.user_question,
      answer: item.generated_answer,
      sources: item.sources,
      candidates: [],
      message: null,
      model_name: item.model_name,
      history_saved: true,
    });
    const matchedDoc = documents.find(
      (d) => d.document_id === item.document_id
    );
    if (matchedDoc) {
      setActiveDocument(matchedDoc);
    }
  };

  const handleClearHistory = async () => {
    await clearHistory();
    setHistoryItems([]);
  };

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-50">
        <Header
          health={health}
          backendConnected={backendConnected}
          checkingHealth={checkingHealth}
          onRefreshHealth={refreshAll}
        />

        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Routes>
            <Route
              path="/"
              element={
                <DashboardPage
                  backendConnected={backendConnected}
                  documents={documents}
                  activeDocument={activeDocument}
                  uploading={uploading}
                  uploadProgress={uploadProgress}
                  uploadError={uploadError}
                  uploadSuccess={uploadSuccess}
                  deletingId={deletingId}
                  qaLoading={qaLoading}
                  qaError={qaError}
                  currentAnswer={currentAnswer}
                  historyItems={historyItems}
                  historyLoading={historyLoading}
                  onUploadFile={handleUploadFile}
                  onSelectDocument={setActiveDocument}
                  onDeleteDocument={handleDeleteDocument}
                  onAskByNumber={handleAskByNumber}
                  onAskFreeText={handleAskFreeText}
                  onSelectHistory={handleSelectHistory}
                  onClearHistory={handleClearHistory}
                  onRetryConnection={refreshAll}
                />
              }
            />
            <Route
              path="/documents"
              element={
                <DocumentsPage
                  documents={documents}
                  activeDocument={activeDocument}
                  loading={docsLoading}
                  deletingId={deletingId}
                  onSelectDocument={setActiveDocument}
                  onDeleteDocument={handleDeleteDocument}
                />
              }
            />
            <Route
              path="/history"
              element={
                <HistoryPage
                  items={historyItems}
                  loading={historyLoading}
                  onSelectHistory={handleSelectHistory}
                  onClearHistory={handleClearHistory}
                />
              }
            />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
