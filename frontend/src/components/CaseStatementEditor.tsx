import React from 'react';
import type { FieldMapping as Mapping } from '../types';

interface Props {
  mapping: Mapping;
  onSave: (updated: Mapping) => void;
  onClose: () => void;
}

export default function CaseStatementEditor({ mapping, onSave, onClose }: Props) {
  const [sourceField, setSourceField] = React.useState(mapping.case_statement?.source_field || mapping.log_field || mapping.ocsf_field);
  const [customMappings, setCustomMappings] = React.useState<Record<string, string>>(() => {
    const map: Record<string, string> = {};
    if (mapping.case_statement?.mappings) {
      for (const [key, val] of Object.entries(mapping.case_statement.mappings)) {
        map[key] = String(val);
      }
    }
    return map;
  });

  const enumValues = mapping.enum_values || {};

  const handleAddMapping = () => {
    const emptyKey = `value_${Object.keys(customMappings).length + 1}`;
    setCustomMappings(prev => ({ ...prev, [emptyKey]: '' }));
  };

  const handleRemoveMapping = (key: string) => {
    const next = { ...customMappings };
    delete next[key];
    setCustomMappings(next);
  };

  const handleSave = () => {
    const parsedMappings: Record<string, number> = {};
    for (const [key, val] of Object.entries(customMappings)) {
      const num = parseInt(val, 10);
      if (!isNaN(num) && num > 0) {
        parsedMappings[key] = num;
      }
    }

    const updated: Mapping = {
      ...mapping,
      log_field: sourceField,
      case_statement: {
        source_field: sourceField,
        target_field: mapping.ocsf_field,
        mappings: parsedMappings,
        default_unknown: 0,
        default_other: 99,
      },
    };
    onSave(updated);
  };

  const knownEnums = Object.entries(enumValues)
    .filter(([k]) => k !== '0' && k !== '99')
    .sort(([a], [b]) => parseInt(a) - parseInt(b));

  const previewLines = ['CASE'];
  previewLines.push(`    WHEN ${sourceField} IS NULL THEN 0`);
  Object.entries(customMappings).forEach(([key, val]) => {
    if (val) previewLines.push(`    WHEN LOWER(${sourceField}) = '${key}' THEN ${val}`);
  });
  previewLines.push('    ELSE 99');
  previewLines.push(`END AS ${mapping.ocsf_field}`);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <div className="modal-title">CASE Statement Editor — {mapping.ocsf_field}</div>

        <div className="mb-16">
          <label className="text-sm text-muted" style={{ display: 'block', marginBottom: 4 }}>Source Field</label>
          <input
            type="text"
            value={sourceField}
            onChange={e => setSourceField(e.target.value)}
            style={{
              width: '100%',
              padding: '8px 12px',
              background: 'var(--bg-primary)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              fontFamily: 'var(--font-mono)',
              fontSize: 13,
            }}
          />
        </div>

        <div className="mb-16">
          <div className="flex items-center justify-between mb-8">
            <label className="text-sm text-muted">Value Mappings</label>
            <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: 11 }}
              onClick={handleAddMapping}>
              + Add
            </button>
          </div>

          {knownEnums.length > 0 && (
            <div className="mb-8" style={{ padding: '8px 12px', background: 'rgba(91,141,239,0.05)', borderRadius: 'var(--radius)', border: '1px solid rgba(91,141,239,0.1)' }}>
              <p className="text-sm text-muted" style={{ marginBottom: 4 }}>
                OCSF defines these enum values for <code style={{ fontSize: 11 }}>{mapping.ocsf_field}</code>:
              </p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {knownEnums.map(([key, caption]) => (
                  <span key={key} className="field-tag" style={{ fontSize: 10, padding: '2px 8px' }}>
                    {key}: {caption}
                  </span>
                ))}
              </div>
            </div>
          )}

          <table className="case-table">
            <thead>
              <tr>
                <th>Source Value</th>
                <th>OCSF ID</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="case-default">NULL</td>
                <td className="case-default">0 (Unknown)</td>
                <td></td>
              </tr>
              {Object.entries(customMappings).map(([key, val]) => (
                <tr key={key}>
                  <td>
                    <input value={key} onChange={e => {
                      const next = { ...customMappings };
                      delete next[key];
                      next[e.target.value] = val;
                      setCustomMappings(next);
                    }} />
                  </td>
                  <td>
                    <input value={val} onChange={e => setCustomMappings(prev => ({ ...prev, [key]: e.target.value }))} />
                  </td>
                  <td>
                    <button className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: 11, color: 'var(--danger)' }}
                      onClick={() => handleRemoveMapping(key)}>
                      ✕
                    </button>
                  </td>
                </tr>
              ))}
              <tr>
                <td className="case-default">ELSE (no match)</td>
                <td className="case-default">99 (Other)</td>
                <td></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="mb-16">
          <label className="text-sm text-muted" style={{ display: 'block', marginBottom: 4 }}>Preview</label>
          <pre style={{
            background: 'var(--bg-primary)',
            padding: 12,
            borderRadius: 'var(--radius)',
            fontSize: 11,
            lineHeight: 1.6,
            overflow: 'auto',
          }}>
            {previewLines.join('\n')}
          </pre>
        </div>

        <div className="modal-actions">
          <button className="btn btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={handleSave}>Save</button>
        </div>
      </div>
    </div>
  );
}
