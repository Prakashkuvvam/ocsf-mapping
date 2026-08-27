import React from 'react';
import type { FieldMapping as Mapping } from '../types';
import CaseStatementEditor from './CaseStatementEditor';

interface Props {
  mappings: Mapping[];
  unmapped: string[];
  onUpdate: (index: number, updated: Mapping) => void;
}

export default function FieldMapping({ mappings, unmapped, onUpdate }: Props) {
  const [expanded, setExpanded] = React.useState<Set<string>>(new Set());
  const [caseEditor, setCaseEditor] = React.useState<{ index: number; mapping: Mapping } | null>(null);

  const toggleExpand = (key: string) => {
    const next = new Set(expanded);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    setExpanded(next);
  };

  const reqOrder = { required: 0, recommended: 1, optional: 2 };
  const grouped = [...mappings].sort((a, b) => (reqOrder[a.requirement as keyof typeof reqOrder] ?? 3) - (reqOrder[b.requirement as keyof typeof reqOrder] ?? 3));

  const renderRow = (m: Mapping, index: number, depth = 0) => {
    const key = `${m.ocsf_field}-${index}`;
    const hasChildren = m.children && m.children.length > 0;
    const isExpanded = expanded.has(key);

    return (
      <React.Fragment key={key}>
        <tr className={depth > 0 ? 'nested-row' : ''}>
          <td>
            <div className="ocsf-field">
              {hasChildren && (
                <span className="expand-toggle" onClick={() => toggleExpand(key)}>
                  {isExpanded ? '▼' : '▶'}
                </span>
              )}
              {depth > 0 && <span className="nested-arrow">↳</span>}
              <span>{m.ocsf_field}</span>
              {m.is_array && <span style={{ color: 'var(--accent)', fontSize: 10, fontWeight: 600 }}>[]</span>}
              {m.object_type && <span style={{ color: 'var(--text-muted)', fontSize: 10 }}>:{m.object_type}</span>}
            </div>
          </td>
          <td>
            <span className={`badge badge-${m.requirement}`}>{m.requirement}</span>
          </td>
          <td>
            {m.static_value !== null && m.static_value !== undefined ? (
              <code style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--accent)' }}>
                {typeof m.static_value === 'object' ? m.static_value.compute || JSON.stringify(m.static_value) : String(m.static_value)}
              </code>
            ) : m.log_field ? (
              <code style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>{m.log_field}</code>
            ) : m.enum_values ? (
              <span style={{ color: 'var(--accent)', fontSize: 12, cursor: 'pointer' }}
                onClick={() => setCaseEditor({ index, mapping: m })}>
                Edit CASE &rarr;
              </span>
            ) : (
              <span className="text-muted" style={{ fontSize: 12 }}>—</span>
            )}
          </td>
          <td>
            {m.static_value !== null && m.static_value !== undefined ? (
              <span className="badge badge-required" style={{ fontSize: 10 }}>CONST</span>
            ) : m.enum_values ? (
              <span className="badge badge-partial" style={{ cursor: 'pointer' }}
                onClick={() => setCaseEditor({ index, mapping: m })}>
                CASE
              </span>
            ) : (
              <span className={`confidence-dot ${m.confidence}`} />
            )}
            <span className="text-sm text-muted">{m.confidence}</span>
          </td>
          <td>
            <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)' }}>
              {m.ocsf_type}
            </span>
          </td>
        </tr>
        {hasChildren && isExpanded && m.children!.map((child, ci) =>
          renderRow(child, index * 1000 + ci, depth + 1)
        )}
      </React.Fragment>
    );
  };

  return (
    <>
      <div className="card">
        <div className="flex items-center justify-between mb-16">
          <div className="card-title" style={{ margin: 0 }}>
            Field Mappings ({mappings.length})
          </div>
          <div className="flex gap-8" style={{ alignItems: 'center' }}>
            <span className="badge badge-required">Required</span>
            <span className="badge badge-recommended">Recommended</span>
            <span className="badge badge-optional">Optional</span>
          </div>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="mapping-table">
            <thead>
              <tr>
                <th style={{ width: '35%' }}>OCSF Field</th>
                <th style={{ width: '12%' }}>Requirement</th>
                <th style={{ width: '25%' }}>Log Field</th>
                <th style={{ width: '15%' }}>Confidence</th>
                <th style={{ width: '13%' }}>Type</th>
              </tr>
            </thead>
            <tbody>
              {grouped.map((m, i) => renderRow(m, i))}
            </tbody>
          </table>
        </div>

        {unmapped.length > 0 && (
          <div className="unmapped-section">
            <div className="unmapped-title">Unmapped Fields ({unmapped.length})</div>
            <div className="unmapped-tags">
              {unmapped.map((f, i) => (
                <span key={i} className="unmapped-tag">{f}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      {caseEditor && (
        <CaseStatementEditor
          mapping={caseEditor.mapping}
          onSave={(updated) => {
            onUpdate(caseEditor.index, updated);
            setCaseEditor(null);
          }}
          onClose={() => setCaseEditor(null)}
        />
      )}
    </>
  );
}
