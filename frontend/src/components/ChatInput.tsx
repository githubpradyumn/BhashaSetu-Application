import React, { useState, useEffect, useRef } from "react";
import { ArrowUp, Loader2 } from "lucide-react";
import { QuerySettings } from "./QuerySettings";

interface ChatInputProps {
  suggestedPrompt: { text: string } | null;
  mode: 'offline' | 'full';
  unavailableReason?: string;
  onSendMessage: (text: string) => void;
  isLoading: boolean;
  useExpansion: boolean;
  setUseExpansion: (val: boolean) => void;
  useReranker: boolean;
  setUseReranker: (val: boolean) => void;
}

const PLACEHOLDER_HINTS = [
  "Ask in English, Hindi, or Hinglish...",
  "पात्रता की शर्तें और लाभ क्या हैं? (What are the eligibility criteria?)",
  "Scheme ke key implementation guidelines kya hain?",
  "What are the budget allocations and timelines?",
  "योजना के तहत आवेदन और सत्यापन प्रक्रिया क्या है?",
];

export const ChatInput: React.FC<ChatInputProps> = ({
  suggestedPrompt,
  mode,
  unavailableReason,
  onSendMessage,
  isLoading,
  useExpansion,
  setUseExpansion,
  useReranker,
  setUseReranker,
}) => {
  const [inputText, setInputText] = useState("");
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    if (suggestedPrompt) {
      setInputText(suggestedPrompt.text);
      textareaRef.current?.focus();
    }
  }, [suggestedPrompt]);

  useEffect(() => {
    const interval = setInterval(() => {
      setPlaceholderIndex((prev) => (prev + 1) % PLACEHOLDER_HINTS.length);
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [inputText]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!inputText.trim() || isLoading || unavailableReason) return;
    onSendMessage(inputText.trim());
    setInputText("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="composer-wrap w-full mx-auto px-4 pb-4 pt-1">
      {/* Unified Executive Composer */}
      <div className="question-composer relative rounded-2xl transition-all p-3">
        {/* Textarea */}
        <textarea
          ref={textareaRef}
          aria-label="Ask a question about your documents"
          aria-describedby="composer-status"
          maxLength={2000}
          rows={1}
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={unavailableReason || PLACEHOLDER_HINTS[placeholderIndex]}
          disabled={isLoading}
          className="w-full resize-none bg-transparent text-sm text-slate-900 dark:text-zinc-100 placeholder:text-zinc-400 dark:placeholder:text-zinc-500 focus:outline-none min-h-[44px] max-h-48 leading-relaxed indic-text px-1"
        />

        {/* Integrated Composer Footer */}
        <div className="flex items-center justify-between pt-2 mt-1 border-t border-slate-100 dark:border-white/[0.04]">
          {/* Left Controls */}
          <QuerySettings
            mode={mode}
            disabled={isLoading}
            useExpansion={useExpansion}
            setUseExpansion={setUseExpansion}
            useReranker={useReranker}
            setUseReranker={setUseReranker}
          />

          {/* Right Action: Send */}
          <button
            type="button"
            onClick={() => handleSubmit()}
            disabled={!inputText.trim() || isLoading || !!unavailableReason}
            className={`send-button w-9 h-9 shrink-0 rounded-xl flex items-center justify-center transition-all ${
              inputText.trim() && !isLoading && !unavailableReason
                ? "bg-zinc-900 text-white dark:bg-white dark:text-zinc-900 hover:opacity-90 active:scale-95 shadow-xs"
                : "bg-slate-100 dark:bg-white/[0.05] text-zinc-400 dark:text-zinc-600 cursor-not-allowed"
            }`}
            title="Send inquiry (Enter)"
            aria-label="Send inquiry"
          >
            {isLoading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-500" />
            ) : (
              <ArrowUp className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between mt-2 px-1 text-[11px] text-zinc-400 dark:text-zinc-500 font-mono">
        <span id="composer-status" role="status">{unavailableReason || (mode === 'offline' ? 'Offline evidence · no generated answer' : 'Answers grounded in your PDFs')}</span>
        <span>Enter ↵ to send</span>
      </div>
    </div>
  );
};
