"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import {
  CheckCircle2, XCircle, Edit3,
  Layers, Package, Info,
  CheckSquare, Square
} from "lucide-react";
import { cn } from "@/lib/utils";

interface Suggestion {
  id: string;
  discipline: string;
  task_label: string;
  source_layer?: string;
  source_block?: string;
  entity_count: number;
  raw_value: number;
  final_value: number;
  unit: string;
  confidence: number;
  status: string;
}

export default function SuggestionsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  // Stage A: promotion -> abstracting (unified pools, idempotent)
  const [promoting, setPromoting] = useState(false);
  const [promoteReport, setPromoteReport] = useState<any>(null);
  const [abstractItems, setAbstractItems] = useState<any[] | null>(null);
  const [abstractFlags, setAbstractFlags] = useState<any[]>([]);
  const [boqReport, setBoqReport] = useState<any>(null);

  async function load() {
    setLoading(true);
    try {
      const { data } = await api.get(`/projects/${projectId}/suggestions?status=PENDING`);
      setSuggestions(data);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [projectId]);

  async function handleReview(id: string, status: 'APPROVED' | 'REJECTED') {
    await api.post(`/projects/${projectId}/suggestions/${id}/review`, { status });
    setSuggestions(s => s.filter(x => x.id !== id));
    setSelected(prev => {
        const next = new Set(prev);
        next.delete(id);
        return next;
    });
  }

  function toggleSelect(id: string) {
    setSelected(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleAll() {
    if (selected.size === suggestions.length) setSelected(new Set());
    else setSelected(new Set(suggestions.map(s => s.id)));
  }

  async function bulkApprove() {
    const ids = Array.from(selected);
    if (!ids.length) return;
    if (!confirm(`Approve ${ids.length} items?`)) return;

    for (const id of ids) {
      await api.post(`/projects/${projectId}/suggestions/${id}/review`, { status: 'APPROVED' });
    }
    load();
    setSelected(new Set());
  }

  async function promoteAndAbstract() {
    setPromoting(true);
    try {
      const { data: report } = await api.post(`/projects/${projectId}/federation/promote`);
      setPromoteReport(report);
      const { data: abstract } = await api.get(`/projects/${projectId}/federation/abstract`);
      setAbstractItems(abstract.items ?? []);
      setAbstractFlags(abstract.flags ?? []);
    } finally {
      setPromoting(false);
    }
  }

  async function generateBoqFromAbstract() {
    const { data } = await api.post(`/projects/${projectId}/federation/boq-from-abstract`, {
      auto_match_rates: true,
    });
    setBoqReport(data);
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-title-sm text-on-surface">Auto-Extracted Suggestions</h2>
          <p className="text-sm text-on-surface-variant">Review and approve quantities detected from CAD drawings.</p>
        </div>
        <div className="flex items-center gap-2">
          {selected.size > 0 && (
            <button onClick={bulkApprove} className="btn-primary py-2">
              Approve Selected ({selected.size})
            </button>
          )}
          <button onClick={load} className="btn-ghost text-xs">Refresh</button>
        </div>
      </div>

      <div className="panel p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-on-surface flex items-center gap-2">
              <Layers size={16} /> Stage A — Promote &amp; Abstract
            </h3>
            <p className="text-xs text-on-surface-variant">
              Promotes QS-approved quantities from both pools (measurements/BBS + extraction)
              into federated quantities, then shows the abstracted totals. Safe to re-run.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={promoteAndAbstract} disabled={promoting} className="btn-primary py-2">
              {promoting ? "Promoting…" : "Promote approved → Abstract"}
            </button>
            <button onClick={generateBoqFromAbstract} className="btn-ghost py-2">
              Generate BOQ from abstract
            </button>
          </div>
        </div>
        {promoteReport && (
          <p className="text-xs text-on-surface-variant">
            Created {promoteReport.created} · Updated {promoteReport.updated} · Skipped {promoteReport.skipped?.length ?? 0}
            {promoteReport.skipped?.length > 0 && (
              <span className="text-error"> — {promoteReport.skipped.map((s: any) => `${s.pool}:${s.reason}`).join("; ")}</span>
            )}
          </p>
        )}
        {promoteReport && promoteReport.created === 0 && promoteReport.updated === 0 && (
          <p className="text-xs text-on-surface-variant">
            Nothing approved to promote yet. Next steps for an uploaded drawing:
            DXF files are analyzed automatically — classify its layers on the
            Calibration page, process it to suggestions, then approve them above.
            DWG files are view-only for now (server extraction awaits the DWG parser),
            so they produce no suggestions to promote.
          </p>
        )}
        {boqReport && (
          <p className="text-xs text-on-surface-variant">
            BOQ items created: {boqReport.created}
            {boqReport.unmatched?.length > 0 && (
              <span className="text-error"> · Unmatched rates (QS to price): {boqReport.unmatched.map((u: any) => u.description).join("; ")}</span>
            )}
          </p>
        )}
        {abstractFlags.length > 0 && (
          <p className="text-xs text-error">
            {abstractFlags.map((f: any) => `${f.code}: ${f.detail}`).join("; ")}
          </p>
        )}
        {abstractItems && abstractItems.length > 0 && (
          <table className="data-table">
            <thead>
              <tr><th>Section</th><th>Category</th><th>Description</th><th className="num">Abstract Qty</th><th>Unit</th><th className="num">Sources</th></tr>
            </thead>
            <tbody>
              {abstractItems.map((g: any) => (
                <tr key={g.item_key}>
                  <td>{g.section}</td><td>{g.category}</td><td>{g.description}</td>
                  <td className="num font-mono font-bold">{g.total_quantity}</td>
                  <td>{g.unit}</td><td className="num">{g.source_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {loading ? (
        <div className="animate-pulse space-y-4">
          {[1,2,3].map(i => <div key={i} className="h-20 bg-surface-low rounded-xl" />)}
        </div>
      ) : suggestions.length === 0 ? (
        <div className="card p-12 text-center space-y-3 border-dashed">
          <Package size={40} className="mx-auto text-outline" />
          <p className="text-on-surface font-medium">No pending suggestions</p>
          <p className="text-sm text-on-surface-variant">Upload a DXF drawing to see automated quantities here.</p>
        </div>
      ) : (
        <div className="panel overflow-hidden">
          <table className="data-table">
            <thead>
              <tr>
                <th className="w-10">
                  <button onClick={toggleAll}>
                    {selected.size === suggestions.length ? <CheckSquare size={16} className="text-accent" /> : <Square size={16} />}
                  </button>
                </th>
                <th>Element / Task</th>
                <th>Source</th>
                <th className="num">Raw Qty</th>
                <th className="num">Final Qty</th>
                <th>Confidence</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {suggestions.map((s) => (
                <tr key={s.id} className={cn(selected.has(s.id) && "bg-orange-50/50")}>
                  <td>
                    <button onClick={() => toggleSelect(s.id)}>
                      {selected.has(s.id) ? <CheckSquare size={16} className="text-accent" /> : <Square size={16} />}
                    </button>
                  </td>
                  <td>
                    <div className="flex flex-col">
                      <span className="font-semibold text-on-surface flex items-center gap-1.5">
                        <span className={cn(
                          "w-2 h-2 rounded-full",
                          s.discipline === 'ARCHITECTURAL' ? 'bg-blue-400' :
                          s.discipline === 'STRUCTURAL' ? 'bg-red-400' : 'bg-green-400'
                        )} />
                        {s.task_label}
                      </span>
                      <span className="text-[10px] text-on-surface-variant uppercase tracking-wider">{s.discipline}</span>
                    </div>
                  </td>
                  <td>
                    <div className="flex flex-col">
                      <span className="text-sm text-on-surface">{s.source_layer || s.source_block}</span>
                      <span className="text-xs text-on-surface-variant">{s.entity_count} entities</span>
                    </div>
                  </td>
                  <td className="num font-mono">{s.raw_value.toFixed(2)}</td>
                  <td className="num font-mono font-bold text-accent">{s.final_value.toFixed(2)} {s.unit}</td>
                  <td>
                    <span className={cn(
                      "px-2 py-0.5 rounded-full text-[10px] font-bold uppercase",
                      s.confidence > 0.8 ? "bg-green-100 text-green-700" :
                      s.confidence > 0.5 ? "bg-yellow-100 text-yellow-700" : "bg-red-100 text-red-700"
                    )}>
                      {(s.confidence * 100).toFixed(0)}%
                    </span>
                  </td>
                  <td>
                    <div className="flex items-center justify-end gap-1">
                      <button onClick={() => handleReview(s.id, 'APPROVED')} className="btn-ghost p-1.5 text-green-600 hover:bg-green-50">
                        <CheckCircle2 size={18} />
                      </button>
                      <button onClick={() => handleReview(s.id, 'REJECTED')} className="btn-ghost p-1.5 text-error hover:bg-red-50">
                        <XCircle size={18} />
                      </button>
                      <button className="btn-ghost p-1.5 text-on-surface-variant">
                        <Edit3 size={18} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
