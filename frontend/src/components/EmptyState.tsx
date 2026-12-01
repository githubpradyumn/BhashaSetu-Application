import { ArrowRight, Check, FileText, Languages, Layers, Sparkles } from "lucide-react";

interface EmptyStateProps {
  onSelectPrompt: (prompt: string) => void;
  documentCount: number;
  readyCount: number;
  onOpenUpload: () => void;
  disabled: boolean;
}
const prompts = [
  { language: "ENGLISH", mark: "Aa", question: "What are the eligibility requirements?", note: "Find the details that matter", color: "teal" },
  { language: "हिन्दी", mark: "अ", question: "आवेदन के लिए कौन से दस्तावेज़ चाहिए?", note: "अपनी भाषा में सवाल पूछें", color: "saffron" },
  { language: "HINGLISH", mark: "Aa + अ", question: "Application ki last date kya hai?", note: "A little Hindi. A little English.", color: "blue" },
];
export function EmptyState({ onSelectPrompt, documentCount, readyCount, onOpenUpload, disabled }: EmptyStateProps) {
  return <div className="welcome-screen">
    <div className="welcome-hero">
      <div className="hero-copy">
        <div className="hero-badge"><span /> YOUR DOCUMENTS. YOUR LANGUAGE.</div>
        <h2>Knowledge shouldn’t<br />have a <em>language barrier.</em></h2>
        <p>Turn your PDFs into a conversation. Ask in English, Hindi, or Hinglish — and follow every answer back to its source.</p>
        <div className="hero-actions"><button onClick={onOpenUpload} className="primary-button"><FileText size={17} /> {documentCount ? "Manage documents" : "Add your first PDF"}<ArrowRight size={16} /></button></div>
      </div>
      <div className="language-illustration" aria-hidden="true">
        <div className="orbit orbit-one" /><div className="orbit orbit-two" />
        <div className="language-chip chip-en">Hello<span>English</span></div><div className="language-chip chip-hi">नमस्ते<span>हिन्दी</span></div><div className="language-chip chip-mix">Namaste<span>Hinglish</span></div>
        <div className="bridge-card"><div className="bridge-icon"><Languages size={32} /></div><strong>One shared<br />understanding.</strong><div className="bridge-line" /><div className="bridge-source"><Check size={12} /> Connected to your sources</div></div>
        <span className="illustration-spark spark-one">✦</span><span className="illustration-spark spark-two">✦</span>
      </div>
    </div>
    <div className="workflow-strip" aria-label="Getting started">
      {[{ icon: FileText, title: "Upload", detail: documentCount ? `${documentCount} PDFs in your library` : "Bring your text-based PDFs", complete: documentCount > 0 }, { icon: Layers, title: "Index", detail: readyCount ? `${readyCount} documents indexed` : "Make your documents searchable", complete: readyCount > 0 && readyCount === documentCount }, { icon: Sparkles, title: "Ask & explore", detail: "Read answers. Check the evidence.", complete: false }].map(({ icon: Icon, title, detail, complete }, i) => <div key={title} className="workflow-step"><div className={`workflow-icon ${complete ? "complete" : ""}`}>{complete ? <Check size={18} /> : <Icon size={18} />}</div><div><span className="eyebrow">STEP 0{i + 1}</span><strong>{title}</strong><p>{detail}</p></div>{i < 2 && <ArrowRight className="workflow-arrow" size={17} />}</div>)}
    </div>
    <div className="prompt-heading"><div><span className="eyebrow">A QUESTION IS A GOOD PLACE TO START</span><h3>Different languages. Same curiosity.</h3></div><span>Adapt these to your PDFs</span></div>
    <div className="prompt-grid">{prompts.map(prompt => <button key={prompt.language} className={`prompt-card ${prompt.color}`} onClick={() => onSelectPrompt(prompt.question)} disabled={disabled || documentCount === 0 || readyCount !== documentCount}><span className="prompt-language">{prompt.language}<span>{prompt.mark}</span></span><strong>{prompt.question}</strong><span className="prompt-note">{prompt.note}<ArrowRight size={17} /></span></button>)}</div>
  </div>;
}
