"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BookOpen, RefreshCw, Search, Trash2, Upload } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type { DocumentDetailResponse, DocumentResponse, KnowledgeSearchResponse } from "@/lib/types";

export default function KnowledgePage() {
  const [docs, setDocs] = useState<DocumentResponse[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<DocumentDetailResponse | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [sourceRef, setSourceRef] = useState("");
  const [uploading, setUploading] = useState(false);

  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<KnowledgeSearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadDocs = useCallback(async () => {
    setError(null);
    try {
      const res = await api.listDocuments(50, 0);
      setDocs(res.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load documents.");
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || uploading) return;
    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.uploadDocument(file, sourceRef.trim() || undefined);
      setNotice(
        res.duplicate
          ? `Document '${res.document.filename}' already indexed (duplicate hash).`
          : `Indexed '${res.document.filename}' (${res.document.metadata_json?.chunk_count ?? "?"} chunks).`,
      );
      setFile(null);
      setSourceRef("");
      await loadDocs();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Document upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleInspect = async (id: string) => {
    setError(null);
    try {
      setSelectedDoc(await api.getDocument(id));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to inspect document.");
    }
  };

  const handleReindex = async (id: string) => {
    setError(null);
    setNotice(null);
    try {
      const updated = await api.reindexDocument(id);
      setNotice(`Re-indexed '${updated.filename}'.`);
      await loadDocs();
      if (selectedDoc?.id === id) setSelectedDoc(await api.getDocument(id));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Re-indexing failed.");
    }
  };

  const handleDelete = async (id: string) => {
    setError(null);
    setNotice(null);
    try {
      await api.deleteDocument(id);
      if (selectedDoc?.id === id) setSelectedDoc(null);
      setNotice("Document deleted.");
      await loadDocs();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Deletion failed.");
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || searching) return;
    setSearching(true);
    setError(null);
    try {
      setSearchResults(await api.searchKnowledge(query.trim(), 4, 0.35));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Semantic search failed.");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="rounded border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-300">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upload Form */}
        <section className="rounded border border-border bg-panel p-4 space-y-3">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Upload className="h-4 w-4 text-accent" /> Upload Runbook (.md, .txt)
          </h2>
          <form onSubmit={handleUpload} className="space-y-3 text-xs">
            <input
              type="file"
              accept=".md,.txt"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-slate-300 file:mr-3 file:rounded file:border file:border-border file:bg-elevated file:px-3 file:py-1.5 file:text-xs file:text-slate-200 hover:file:bg-slate-800"
            />
            <input
              type="text"
              value={sourceRef}
              onChange={(e) => setSourceRef(e.target.value)}
              placeholder="Optional source reference (e.g. documents/runbooks/custom.md)"
              className="w-full rounded border border-border bg-canvas px-3 py-1.5 text-slate-100 placeholder:text-slate-500"
            />
            <button
              type="submit"
              disabled={!file || uploading}
              className="rounded bg-accent px-4 py-1.5 font-medium text-white hover:bg-blue-600 disabled:opacity-50"
            >
              {uploading ? "Indexing..." : "Upload & Index"}
            </button>
          </form>
        </section>

        {/* Semantic Search Test */}
        <section className="rounded border border-border bg-panel p-4 space-y-3">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Search className="h-4 w-4 text-accent" /> Test Semantic Search (pgvector)
          </h2>
          <form onSubmit={handleSearch} className="flex gap-2 text-xs">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a runbook question (e.g. What causes Nginx 502?)"
              className="flex-1 rounded border border-border bg-canvas px-3 py-1.5 text-slate-100 placeholder:text-slate-500"
            />
            <button
              type="submit"
              disabled={searching || !query.trim()}
              className="rounded bg-elevated border border-border px-3 py-1.5 font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
            >
              {searching ? "Searching..." : "Search"}
            </button>
          </form>
          {searchResults && (
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {searchResults.count === 0 ? (
                <p className="text-xs text-slate-500">No matching passages above threshold.</p>
              ) : (
                searchResults.hits.map((hit, i) => (
                  <div key={i} className="rounded border border-border bg-canvas p-2.5 text-xs">
                    <div className="flex items-center justify-between font-mono text-[11px] text-blue-300">
                      <span>
                        {hit.filename} {hit.section_title ? `• ${hit.section_title}` : ""}
                      </span>
                      <span>sim: {hit.similarity.toFixed(4)}</span>
                    </div>
                    <p className="mt-1 text-slate-300 line-clamp-3">{hit.content}</p>
                  </div>
                ))
              )}
            </div>
          )}
        </section>
      </div>

      {/* Document Table */}
      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-border flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-slate-400" /> Indexed Documents ({docs.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-elevated text-slate-400 uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5">Filename</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Chunks</th>
                <th className="px-4 py-2.5">Size</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {docs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No documents indexed yet.
                  </td>
                </tr>
              ) : (
                docs.map((doc) => (
                  <tr key={doc.id} className="hover:bg-elevated/50">
                    <td className="px-4 py-2.5 font-mono text-slate-200">
                      <button
                        type="button"
                        onClick={() => handleInspect(doc.id)}
                        className="hover:text-blue-400 underline-offset-2 hover:underline"
                      >
                        {doc.filename}
                      </button>
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={doc.status} />
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-300">
                      {String(doc.metadata_json?.chunk_count ?? "--")}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">{doc.size_bytes} B</td>
                    <td className="px-4 py-2.5 text-right space-x-2">
                      <button
                        type="button"
                        onClick={() => handleReindex(doc.id)}
                        title="Re-index"
                        className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-2 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
                      >
                        <RefreshCw className="h-3 w-3" /> Re-index
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(doc.id)}
                        title="Delete"
                        className="inline-flex items-center gap-1 rounded border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[11px] text-rose-300 hover:bg-rose-500/20"
                      >
                        <Trash2 className="h-3 w-3" /> Delete
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {selectedDoc && (
        <section className="rounded border border-border bg-panel p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100">
            Chunks for {selectedDoc.filename} ({selectedDoc.chunks.length})
          </h3>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {selectedDoc.chunks.map((c) => (
              <div key={c.id} className="rounded border border-border bg-canvas p-3 text-xs">
                <div className="font-mono text-[11px] text-slate-400 mb-1">
                  Chunk #{c.chunk_index} {c.section_title ? `• ${c.section_title}` : ""}
                </div>
                <pre className="whitespace-pre-wrap text-slate-300 font-sans">{c.content}</pre>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
