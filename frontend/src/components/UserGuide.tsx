import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, BookOpen, Check, FileText, Layers, MessageSquare, Search, X } from "lucide-react";

interface GuideProps {
  open: boolean;
  onClose: () => void;
  onOpenUpload: () => void;
  documentCount: number;
  readyCount: number;
}
const steps = [
  { icon: FileText, title: "Bring your documents", eyebrow: "01 / Your knowledge", text: "Upload text-based PDFs using Add PDF Documents in the sidebar. You can select several files or drag them into the upload area.", tip: "Use PDFs with selectable text. Scanned images need OCR first. Each upload can contain up to 10 PDFs, with a limit of 20 MB and 500 pages per file." },
  { icon: Layers, title: "Make them searchable", eyebrow: "02 / Prepare your library", text: "Choose a mode, then click Index Knowledge Base. Indexing turns your PDFs into searchable passages. Wait until your documents show Indexed before asking a question.", tip: "Start with Offline evidence for a quick local search. Full RAG needs installed neural models and a full index. After adding documents or switching from an offline index to full mode, index again." },
  { icon: MessageSquare, title: "Ask in your own words", eyebrow: "03 / Start a conversation", text: "Type a specific question in English, Hindi, or Hinglish. Press Enter to send, or Shift + Enter for a new line. Each question is searched independently, so include the relevant details every time.", tip: "Offline mode matches words and shows original passages. Full RAG can search across languages and generate an answer when Gemini is available. Answer language controls generated text only." },
  { icon: BookOpen, title: "Follow the evidence", eyebrow: "04 / Read with confidence", text: "Expand the sources below a response to read the retrieved passages. Open a PDF page link to check the original document. Use Research trace to inspect how the search found its evidence.", tip: "A citation check verifies that the source and page exist. It does not prove that every claim is supported. Read warnings and check the passages before relying on an answer." },
];
const features = [
  ["Offline evidence", "Local search", "Finds passages using matching words (BM25). Works without model downloads or API keys after setup. It shows the document’s original language and does not translate or generate an answer."],
  ["Full multilingual RAG", "Cross-language questions", "Combines semantic search and word matching, with optional reranking and expansion. Requires neural dependencies, downloaded models, and a full index. Gemini access is needed for generated answers; relevant passages remain visible if generation fails."],
  ["Answer language", "Choose your output", "Auto asks the generator to follow your question’s language. English, Hindi, or Hinglish requests that output language. This setting does not translate offline passages."],
  ["Expansion", "Full mode only", "Asks Gemini for alternate phrasings and translations of your question, then searches them together. Useful for vocabulary and language differences; adds an API call and can increase waiting time. If it fails, search uses the original question."],
  ["Rerank", "Full mode only", "Uses a cross-encoder to reorder the retrieved passages by relevance to your question. It can improve which evidence appears first, but adds CPU work. If unavailable, the app shows the fused ranking and a warning."],
  ["Sources & page links", "Check the original", "Shows retrieved passages, their PDF filenames, physical page numbers and citation identifiers such as S1. Some retrieved sources may not be cited in the answer. Open the original PDF to inspect context."],
  ["Research trace", "Understand the search", "Expands the original and alternate queries, retrieval results, fused ranking, timing, model settings and citation checks. Useful when comparing settings or investigating an unexpected result."],
  ["Full Re-index", "Rebuild from scratch", "Rebuilds the index for your uploaded documents instead of reusing unchanged embeddings. Use it when you need a fresh index. It does not delete your PDFs and may take longer in full mode."],
  ["Refresh & delete", "Manage your library", "Refresh updates the displayed document list and indexing status. The × button beside a file deletes that PDF and its index entries after confirmation. Deletion cannot be undone in the app; keep your original files."],
  ["Clear conversation", "A fresh workspace", "The trash button in the header clears the current chat after confirmation. Your uploaded documents and index stay available. Chat messages are temporary and are cleared when you reload the page."],
  ["Appearance & copy", "Make it yours", "The sun/moon button switches light and dark appearance and remembers your choice in this browser. Copy response places the answer text on your clipboard. The server status shows connectivity, not whether every external service is working."],
];
const troubleshooting = [
  ["I uploaded a PDF, but cannot ask about it", "Click Index Knowledge Base after uploading. All documents must match the current index. If you changed from an offline index to full mode, index again in full mode."],
  ["The answer is a list of passages", "You are using Offline evidence mode, or generation is unavailable. Offline mode intentionally returns original passages. Switch to Full multilingual RAG and index in full mode for generated answers when Gemini is available."],
  ["Gemini or expansion is unavailable", "Check the warning. The server needs a valid Gemini key, model access, network connectivity and quota. A configured key alone does not guarantee success. You can still use offline evidence search."],
  ["My Hindi PDF looks correct but searches poorly", "Try copying a sentence from the PDF. Scans and some legacy fonts do not produce reliable extracted text. Use a text-based or OCR-processed copy; OCR is not included in this app."],
  ["The app says Server offline", "Start the backend using start.bat and keep its terminal open. Refresh the page once the server is running. The backup interface is available at /demo when the backend is reachable."],
];

export function UserGuide({ open, onClose, onOpenUpload, documentCount, readyCount }: GuideProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [section, setSection] = useState("start");
  const [step, setStep] = useState(0);
  const [search, setSearch] = useState("");
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      const previous = document.activeElement as HTMLElement | null;
      dialog.showModal();
      return () => { dialog.close(); previous?.focus(); };
    }
    if (!open && dialog.open) dialog.close();
  }, [open]);
  const current = steps[step];
  const Icon = current.icon;
  const filtered = features.filter(feature => feature.join(" ").toLowerCase().includes(search.toLowerCase()));
  return <dialog ref={dialogRef} className="guide-dialog" aria-labelledby="guide-title" onCancel={onClose} onClose={onClose}
    onKeyDown={event => {
      if (event.key === 'Escape') { event.preventDefault(); onClose(); return; }
      if (event.key !== 'Tab') return;
      const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), a[href], summary, [tabindex="0"]')).filter(el => el.getClientRects().length > 0);
      const first = controls[0], last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    }}>
    <div className="guide-header">
      <div><span className="eyebrow">A LITTLE HELP, A LOT OF POSSIBILITIES</span><h2 id="guide-title">Your guide to BhashaSetu</h2></div>
      <button autoFocus onClick={onClose} className="icon-button" aria-label="Close guide"><X size={20} /></button>
    </div>
    <nav className="guide-navigation" aria-label="Guide sections">
      {[["start", "Quick start"], ["features", "Feature guide"], ["help", "Troubleshooting"]].map(([id, label]) => <button key={id} aria-pressed={section === id} onClick={() => setSection(id)}>{label}</button>)}
    </nav>
    <div className="guide-body">
      {section === "start" && <>
        <div className="guide-progress" aria-label="Walkthrough steps">{steps.map((s, i) => <button key={s.title} onClick={() => setStep(i)} aria-current={i === step ? "step" : undefined} aria-label={`Step ${i + 1}: ${s.title}`}>{String(i + 1).padStart(2, "0")}<span>{s.title}</span></button>)}</div>
        <div className="walkthrough-card" aria-live="polite"><div className="walkthrough-icon"><Icon size={30} /></div><span className="eyebrow">{current.eyebrow}</span><h3>{current.title}</h3><p>{current.text}</p><div className="guide-tip"><strong>Good to know</strong><p>{current.tip}</p></div></div>
        <div className="walkthrough-actions"><button className="secondary-button" disabled={step === 0} onClick={() => setStep(step - 1)}><ArrowLeft size={16} /> Back</button><span>{step + 1} of 4</span>{step < 3 ? <button className="primary-button" onClick={() => setStep(step + 1)}>Next step <ArrowRight size={16} /></button> : <button className="primary-button" onClick={() => { onClose(); onOpenUpload(); }}>Open my library <ArrowRight size={16} /></button>}</div>
        <div className="guide-checklist"><span><Check size={16} /> {documentCount} PDFs uploaded</span><span><Layers size={16} /> {readyCount} ready in the current index</span></div>
      </>}
      {section === "features" && <><label className="guide-search"><Search size={18} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Find a feature, e.g. indexing or citations" aria-label="Search feature guide" /></label><div className="feature-guide-grid">{filtered.map(([title, tag, description]) => <article key={title}><span className="eyebrow">{tag}</span><h3>{title}</h3><p>{description}</p></article>)}</div>{filtered.length === 0 && <p className="guide-no-results">No matching feature. Try “index”, “language”, or “sources”.</p>}</>}
      {section === "help" && <div className="guide-faq">{troubleshooting.map(([title, answer]) => <details key={title}><summary>{title}</summary><p>{answer}</p></details>)}<a href="/demo" target="_blank" rel="noreferrer" className="secondary-button">Open backup interface <ArrowRight size={16} /></a></div>}
    </div>
    <div className="guide-footer"><BookOpen size={15} /><span>Open this guide anytime using <strong>Help</strong> in the header.</span></div>
  </dialog>;
}
