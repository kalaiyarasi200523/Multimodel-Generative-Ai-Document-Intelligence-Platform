import React, { useEffect, useState } from "react";
import { FileText, Loader2, Search, Sparkles } from "lucide-react";
import { searchApi } from "../services/api";
import { Card, EmptyState } from "../components/UI";

const CATEGORIES = [
  "All",
  "Business Agreement",
  "Legal Document",
  "Financial Report",
  "Invoice",
  "Research Paper",
  "General Report",
  "Other",
];

interface SearchHit {
  document_id: number;
  document_name: string;
  category: string;
  file_type: string;
  page_number: number;
  section_title: string;
  snippet: string;
  score: number;
  match_type: string;
  created_at: string;
}

export const SearchPage: React.FC<{ initialQuery?: string }> = ({ initialQuery = "" }) => {
  const [query, setQuery] = useState(initialQuery);
  const [mode, setMode] = useState<"hybrid" | "semantic" | "keyword">("hybrid");
  const [category, setCategory] = useState("All");
  const [entity, setEntity] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [results, setResults] = useState<SearchHit[]>([]);
  const [searching, setSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const runSearch = async (overrideQuery?: string) => {
    setSearching(true);
    setHasSearched(true);
    try {
      const res = await searchApi.query({
        query: overrideQuery !== undefined ? overrideQuery : query,
        mode,
        category: category !== "All" ? category : undefined,
        entity: entity || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        top_k: 20,
      });
      setResults(res.data?.results || []);
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    if (initialQuery) {
      setQuery(initialQuery);
      runSearch(initialQuery);
    } else {
      runSearch("");
    }
  }, [initialQuery]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Search &amp; Discovery</h1>
        <p className="text-sm text-slate-500 mt-1">
          Hybrid semantic + keyword search across documents, extracted entities, dates, and page-level snippets.
        </p>
      </div>

      <Card className="p-5 space-y-4">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && runSearch()}
              placeholder="Search by document name, semantic concept, clause, or exact keyword..."
              className="w-full pl-10 pr-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            />
          </div>
          <div className="flex rounded-xl bg-slate-100 p-1">
            {(["hybrid", "semantic", "keyword"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all ${
                  mode === m ? "bg-white text-blue-700 shadow-sm" : "text-slate-600"
                }`}
              >
                {m}
              </button>
            ))}
          </div>
          <button
            onClick={() => runSearch()}
            disabled={searching}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-md"
          >
            {searching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Search
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                Category: {c}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="Filter by extracted entity / party..."
            className="px-3 py-2 text-xs border border-slate-200 rounded-xl"
          />
          <div className="flex items-center gap-2">
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="flex-1 px-2.5 py-2 text-xs border border-slate-200 rounded-xl"
            />
            <span className="text-xs text-slate-400">to</span>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="flex-1 px-2.5 py-2 text-xs border border-slate-200 rounded-xl"
            />
          </div>
        </div>
      </Card>

      {hasSearched && results.length === 0 ? (
        <EmptyState
          icon={<Search className="w-7 h-7" />}
          title="No matching documents or snippets"
          description="Try broadening your search query, switching to Hybrid mode, or clearing entity/category filters."
        />
      ) : (
        <div className="space-y-3">
          {results.map((hit, idx) => (
            <Card key={`${hit.document_id}-${hit.page_number}-${idx}`} className="p-4 hover:shadow-md transition-shadow">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-blue-600" />
                  <span className="text-sm font-bold text-slate-900">{hit.document_name}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 text-[10px] font-bold uppercase text-slate-600">
                    {hit.file_type}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-violet-50 text-[11px] font-semibold text-violet-700">
                    {hit.category}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold">
                    Page {hit.page_number}
                  </span>
                  <span className="text-slate-500 capitalize">
                    {hit.match_type} ({Math.round(hit.score * 100)}%)
                  </span>
                </div>
              </div>
              <p className="text-xs font-semibold text-slate-500 mb-1">{hit.section_title}</p>
              <p className="text-xs text-slate-700 leading-relaxed whitespace-pre-wrap">{hit.snippet}</p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
