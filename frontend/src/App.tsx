import { useState, useEffect, useRef } from "react";
import { api, ApiError } from "./api/client";
import { ChatMessageItem, ToastMessage, QueryRequest, HealthResponse } from "./types";
import { Header } from "./components/Header";
import { Sidebar } from "./components/Sidebar";
import { ChatMessage } from "./components/ChatMessage";
import { ChatInput } from "./components/ChatInput";
import { EmptyState } from "./components/EmptyState";
import { UserGuide } from "./components/UserGuide";
import { ToastContainer } from "./components/Toast";
import { Loader2, Languages, Radio } from "lucide-react";

export default function App() {
  // Theme state
  const [isDarkMode, setIsDarkMode] = useState<boolean>(() => {
    return (
      localStorage.getItem("bhasharag_theme") === "dark" ||
      (!localStorage.getItem("bhasharag_theme") &&
        window.matchMedia("(prefers-color-scheme: dark)").matches)
    );
  });

  // UI state
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isGuideOpen, setIsGuideOpen] = useState(false);
  const [suggestedPrompt, setSuggestedPrompt] = useState<{ text: string } | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  // Backend status & document state
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [documents, setDocuments] = useState<string[]>([]);
  const [documentStatus, setDocumentStatus] = useState<Record<string, boolean>>({});
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [mode, setMode] = useState<'offline' | 'full'>('offline');
  const [answerLanguage, setAnswerLanguage] = useState<'auto' | 'English' | 'Hindi' | 'Hinglish'>('auto');
  const [isLoadingDocs, setIsLoadingDocs] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isIndexing, setIsIndexing] = useState(false);
  const [deletingDocument, setDeletingDocument] = useState<string | null>(null);
  const [documentsError, setDocumentsError] = useState<string | null>(null);
  const [hasLoadedDocs, setHasLoadedDocs] = useState(false);
  const [indexedCount, setIndexedCount] = useState<number | null>(null);

  // Chat & Query Settings state
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [isQuerying, setIsQuerying] = useState(false);
  const [useExpansion, setUseExpansion] = useState(true);
  const [useReranker, setUseReranker] = useState(true);

  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const operationRef = useRef(false);
  const refreshVersion = useRef(0);
  const isBusy = isQuerying || isIndexing || isUploading || deletingDocument !== null;
  const readyCount = documents.filter(name => documentStatus[name]).length;
  const unavailableReason = backendOnline === null ? 'Connecting to the server...'
    : backendOnline === false ? 'Server offline. Retry the connection to continue.'
    : documentsError ? 'Refresh your library before asking a question.'
    : !hasLoadedDocs ? 'Loading your library...'
    : documents.length === 0 ? 'Upload and index a PDF to begin'
    : readyCount !== documents.length ? 'Index your documents before asking'
    : mode === 'full' && !health?.dense_index_ready ? 'Index your documents in full mode first'
    : undefined;

  // Dark mode class sync
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("bhasharag_theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("bhasharag_theme", "light");
    }
  }, [isDarkMode]);

  // Toast helpers
  const addToast = (
    type: ToastMessage["type"],
    title: string,
    message?: string,
    duration: number = 4000,
  ) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, type, title, message, duration }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, duration);
  };

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  // Check Backend Health & Fetch Documents
  const checkHealthAndDocs = async () => {
    const version = ++refreshVersion.current;
    setIsLoadingDocs(true);
    const [healthResult, docsResult] = await Promise.allSettled([api.getHealth(), api.getDocuments()]);
    // Ignore a response started before a newer refresh or library operation.
    if (version !== refreshVersion.current) return;
    if (healthResult.status === 'fulfilled') {
      setBackendOnline(healthResult.value.status === 'ok');
      setHealth(healthResult.value);
      setIndexedCount(healthResult.value.indexed_documents);
    } else {
      setBackendOnline(false);
      setHealth(null);
    }
    if (docsResult.status === 'fulfilled') {
      setDocuments(docsResult.value.documents);
      setDocumentStatus(Object.fromEntries(docsResult.value.details.map(d => [d.name, d.indexed])));
      setHasLoadedDocs(true);
      setDocumentsError(null);
    } else {
      setDocumentsError('Your library could not be refreshed. Please retry.');
    }
    setIsLoadingDocs(false);
  };

  useEffect(() => {
    checkHealthAndDocs();
    const interval = setInterval(() => { if (!operationRef.current) void checkHealthAndDocs(); }, 25000);
    return () => { clearInterval(interval); refreshVersion.current++; };
  }, []);

  // Auto-scroll chat to bottom
  const scrollToBottom = (smooth = true) => {
    messagesEndRef.current?.scrollIntoView({
      behavior: smooth ? "smooth" : "auto",
    });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isQuerying]);

  // Handle PDF file uploads
  const handleUploadFiles = async (files: File[]) => {
    if (operationRef.current || backendOnline !== true) return;
    operationRef.current = true;
    refreshVersion.current++;
    try {
      setIsUploading(true);
      const result = await api.uploadFiles(files);
      const duplicates = result.duplicates?.length || 0;
      addToast(
        result.files.length ? "success" : "info",
        result.files.length ? "Upload Successful" : "Already in your library",
        `${result.files.length ? `Added ${result.files.length} PDF${result.files.length === 1 ? '' : 's'}. Index your library to make them searchable.` : 'No new files were added.'}${duplicates ? ` Skipped ${duplicates} duplicate${duplicates === 1 ? '' : 's'}.` : ''}`,
      );
      await checkHealthAndDocs();
    } catch (err: any) {
      console.error("Upload failed:", err);
      addToast(
        "error",
        "Upload Failed",
        err.detail || err.message || "Could not upload PDF files.",
      );
    } finally {
      setIsUploading(false);
      setIsLoadingDocs(false);
      operationRef.current = false;
    }
  };

  // Handle Document Indexing
  const handleIndexDocuments = async (reset: boolean) => {
    if (operationRef.current || backendOnline !== true || !documents.length) return;
    operationRef.current = true;
    refreshVersion.current++;
    try {
      setIsIndexing(true);
      const res = await api.indexDocuments(reset, mode);
      setIndexedCount(res.files_indexed);
      await checkHealthAndDocs();
      addToast(
        "success",
        "Knowledge Base Indexed",
        `Successfully indexed ${res.files_indexed} document${
          res.files_indexed !== 1 ? "s" : ""
        }.`,
      );
    } catch (err: any) {
      console.error("Indexing failed:", err);
      addToast(
        "error",
        "Indexing Failed",
        err.detail || err.message || "Failed to index documents.",
      );
    } finally {
      setIsIndexing(false);
      setIsLoadingDocs(false);
      operationRef.current = false;
    }
  };

  // Handle Question Asking
  const handleSendMessage = async (question: string) => {
    if (!question.trim() || operationRef.current || unavailableReason) return;
    operationRef.current = true;

    const userMessageId = Math.random().toString(36).substring(2, 9);
    const userMsg: ChatMessageItem = {
      id: userMessageId,
      role: "user",
      content: question,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsQuerying(true);

    const queryPayload: QueryRequest = {
      question,
      use_expansion: useExpansion,
      use_reranker: useReranker,
      mode,
      answer_language: answerLanguage,
    };

    try {
      const response = await api.query(queryPayload);

      const assistantMsg: ChatMessageItem = {
        id: Math.random().toString(36).substring(2, 9),
        role: "assistant",
        content: response.answer,
        sources: response.sources || [],
        research: response,
        timestamp: new Date(),
        queryConfig: {
          use_expansion: useExpansion,
          use_reranker: useReranker,
        },
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      console.error("Query failed:", err);
      const is404 = err instanceof ApiError && err.status === 404;

      const errorMsg: ChatMessageItem = {
        id: Math.random().toString(36).substring(2, 9),
        role: "assistant",
        content: is404
          ? "No indexed documents found in the system. Please upload PDFs and index them first."
          : err.detail ||
            err.message ||
            "An error occurred while generating the answer.",
        timestamp: new Date(),
        isError: !is404,
        is404NotIndexed: is404,
      };

      setMessages((prev) => [...prev, errorMsg]);

      if (!is404) {
        addToast(
          "error",
          "Query Failed",
          err.detail || err.message || "Failed to retrieve grounded answer.",
        );
      }
    } finally {
      setIsQuerying(false);
      operationRef.current = false;
    }
  };

  const handleClearChat = () => {
    if (operationRef.current) return;
    if (window.confirm("Are you sure you want to clear this conversation?")) {
      setMessages([]);
    }
  };

  const handleDeleteDocument = async (name: string) => {
    if (operationRef.current || backendOnline !== true) return;
    operationRef.current = true;
    refreshVersion.current++;
    setDeletingDocument(name);
    try {
      await api.deleteDocument(name);
      addToast('success', 'Document deleted', name);
    } catch (err) {
      addToast('error', 'Delete failed', err instanceof Error ? err.message : 'Please retry.');
    } finally {
      await checkHealthAndDocs();
      setDeletingDocument(null);
      operationRef.current = false;
    }
  };

  return (
    <div className="studio-shell flex w-full overflow-hidden text-slate-900 dark:text-zinc-100 font-sans">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
        documents={documents}
        isLoadingDocs={isLoadingDocs}
        onRefreshDocs={() => { if (!operationRef.current) void checkHealthAndDocs(); }}
        onUploadFiles={handleUploadFiles}
        isUploading={isUploading}
        onIndexDocuments={handleIndexDocuments}
        isIndexing={isIndexing}
        indexedCount={indexedCount}
        documentStatus={documentStatus}
        disabled={isBusy || backendOnline !== true}
        isBusy={isBusy}
        deletingDocument={deletingDocument}
        documentsError={documentsError}
        onDelete={handleDeleteDocument}
      />

      {/* Main Content Viewport */}
      <div className="studio-main flex-1 flex flex-col h-full min-w-0">
        {/* Header */}
        <Header
          isSidebarOpen={isSidebarOpen}
          setIsSidebarOpen={setIsSidebarOpen}
          isDarkMode={isDarkMode}
          setIsDarkMode={setIsDarkMode}
          onClearChat={handleClearChat}
          hasMessages={messages.length > 0}
          isBusy={isBusy}
          backendOnline={backendOnline}
          documentCount={documents.length}
          onOpenGuide={() => setIsGuideOpen(true)}
        />

        <div className="workspace-toolbar">
          <label className="toolbar-field"><Radio size={15} /><span>Search mode</span><select aria-label="Retrieval mode" value={mode} disabled={isBusy} onChange={e => setMode(e.target.value as typeof mode)}>
            <option value="offline">Offline evidence retrieval</option><option value="full">Full multilingual RAG</option>
          </select></label>
          <label className="toolbar-field"><Languages size={15} /><span>Answer in</span><select aria-label="Answer language" value={answerLanguage} disabled={mode === 'offline' || isQuerying} title={mode === 'offline' ? 'Full mode only. Offline passages keep their original language.' : 'Language for generated answers'} onChange={e => setAnswerLanguage(e.target.value as typeof answerLanguage)}>
            {['auto','English','Hindi','Hinglish'].map(l => <option key={l}>{l}</option>)}
          </select></label>
          <div role="status" className="mode-description">{mode === 'offline' ? 'Local passage search · original document language · no AI generation' : `Full index: ${health?.dense_index_ready ? 'ready' : 'index your documents'} · Gemini: ${health?.gemini_configured ? 'key configured; service access required' : 'key missing'}`}</div>
        </div>
        {(backendOnline === false || documentsError) && <div className="connection-notice" role="status"><span>{backendOnline === false ? 'Server offline. Start the backend, then retry the connection.' : documentsError}</span><button disabled={isLoadingDocs || isBusy} onClick={() => void checkHealthAndDocs()}>{isLoadingDocs ? 'Connecting...' : 'Retry connection'}</button></div>}
        {/* Chat / Content Viewport */}
        <main className="workspace-content flex-1 overflow-y-auto px-4 sm:px-6 py-6 flex flex-col">
          {messages.length === 0 ? (
            <EmptyState
              onSelectPrompt={(prompt) => setSuggestedPrompt({ text: prompt })}
              documentCount={documents.length}
              readyCount={readyCount}
              disabled={isBusy || !!unavailableReason}
              onOpenUpload={() => setIsSidebarOpen(true)}
            />
          ) : (
            <div className="max-w-3xl w-full mx-auto flex-1">
              {messages.map((msg) => (
                <ChatMessage
                  key={msg.id}
                  message={msg}
                  onOpenUpload={() => setIsSidebarOpen(true)}
                />
              ))}

              {/* Thinking / Retrieval Status */}
              {isQuerying && (
                <div className="flex items-center gap-2.5 py-4 text-xs font-mono text-zinc-400 animate-fade-in">
                  <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-500" />
                  <span>
                    {mode === 'offline' ? 'Searching document passages...' : 'Retrieving evidence and generating a grounded response...'}
                  </span>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}
        </main>

        {/* Bottom Input Area */}
        <footer className="composer-footer shrink-0 pt-2">
          <ChatInput
            suggestedPrompt={suggestedPrompt}
            mode={mode}
            unavailableReason={unavailableReason}
            onSendMessage={handleSendMessage}
            isLoading={isBusy}
            useExpansion={useExpansion}
            setUseExpansion={setUseExpansion}
            useReranker={useReranker}
            setUseReranker={setUseReranker}
          />
        </footer>
      </div>

      {/* Toast Notification Container */}
      <ToastContainer toasts={toasts} onDismiss={removeToast} />
      <UserGuide open={isGuideOpen} onClose={() => setIsGuideOpen(false)} onOpenUpload={() => setIsSidebarOpen(true)} documentCount={documents.length} readyCount={documents.filter(name => documentStatus[name]).length} />
    </div>
  );
}
