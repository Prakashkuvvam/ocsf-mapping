import React from 'react';

interface Props {
  versions: string[];
  selected: string;
  onChange: (v: string) => void;
}

export default function VersionSelector({ versions, selected, onChange }: Props) {
  return (
    <div className="card">
      <div className="card-title">OCSF Version</div>
      <select value={selected} onChange={e => onChange(e.target.value)} style={{ width: '100%' }}>
        {versions.map(v => (
          <option key={v} value={v}>{v}</option>
        ))}
      </select>
      <p className="text-sm text-muted mt-8">
        Schema version determines available classes, objects, and attributes.
      </p>
    </div>
  );
}
