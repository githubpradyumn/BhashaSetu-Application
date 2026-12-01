import React from "react";
import {
  Sparkles,
  SlidersHorizontal,
} from "lucide-react";

interface QuerySettingsProps {
  mode: 'offline' | 'full';
  disabled: boolean;
  useExpansion: boolean;
  setUseExpansion: (val: boolean) => void;
  useReranker: boolean;
  setUseReranker: (val: boolean) => void;
}

export const QuerySettings: React.FC<QuerySettingsProps> = ({
  mode,
  disabled,
  useExpansion,
  setUseExpansion,
  useReranker,
  setUseReranker,
}) => {
  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      {/* Query Expansion Micro-toggle */}
      <button
        type="button"
        onClick={() => setUseExpansion(!useExpansion)}
        disabled={mode === 'offline' || disabled}
        aria-pressed={mode === 'full' && useExpansion}
        className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-all ${
          mode === 'full' && useExpansion
            ? "bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-500/20"
            : "text-zinc-500 dark:text-zinc-400 hover:text-zinc-800 dark:hover:text-zinc-200 hover:bg-slate-100 dark:hover:bg-white/[0.04]"
        }`}
        title={mode === 'offline' ? 'Expansion is available in full mode only' : 'Search alternate phrasings and translations using Gemini'}
      >
        <Sparkles className="w-3 h-3" />
        <span>Expansion</span>
      </button>

      {/* Reranker Micro-toggle */}
      <button
        type="button"
        onClick={() => setUseReranker(!useReranker)}
        disabled={mode === 'offline' || disabled}
        aria-pressed={mode === 'full' && useReranker}
        className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-all ${
          mode === 'full' && useReranker
            ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20"
            : "text-zinc-500 dark:text-zinc-400 hover:text-zinc-800 dark:hover:text-zinc-200 hover:bg-slate-100 dark:hover:bg-white/[0.04]"
        }`}
        title={mode === 'offline' ? 'Reranking is available in full mode only' : 'Reorder evidence by semantic relevance'}
      >
        <SlidersHorizontal className="w-3 h-3" />
        <span>Rerank</span>
      </button>


    </div>
  );
};
