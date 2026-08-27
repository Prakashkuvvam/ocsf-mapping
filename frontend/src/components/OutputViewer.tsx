import React from 'react';

interface Props {
  json: Record<string, unknown>;
  sql: Record<string, string>;
}

export default function OutputViewer({ json, sql }: Props) {
  const [tab, setTab] = React.useState<'json' | 'sql'>('json');
  const [copied, setCopied] = React.useState(false);

  const handleCopy = () => {
    const content = tab === 'json' ? JSON.stringify(json, null, 2) : Object.entries(sql).map(([field, stmt]) => `-- ${field}\n${stmt}`).join('\n\n');
    navigator.clipboard.writeText(content).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  const handleDownload = () => {
    const content = tab === 'json' ? JSON.stringify(json, null, 2) : Object.entries(sql).map(([field, stmt]) => `-- ${field}\n${stmt}`).join('\n\n');
    const blob = new Blob([content], { type: tab === 'json' ? 'application/json' : 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = tab === 'json' ? 'ocsf_output.json' : 'ocsf_case_statements.sql';
    a.click();
    URL.revokeObjectURL(url);
  };

  const jsonStr = JSON.stringify(json, null, 2);

  const sqlEntries = Object.entries(sql);

  return (
    <div className="card">
      <div className="card-title">OCSF Output</div>

      <div className="output-viewer">
        <div className="output-header">
          <span className={`tab ${tab === 'json' ? 'active' : ''}`} onClick={() => setTab('json')}>
            OCSF JSON
          </span>
          <span className={`tab ${tab === 'sql' ? 'active' : ''}`} onClick={() => setTab('sql')}>
            CASE Statements ({sqlEntries.length})
          </span>
          <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" style={{ padding: '6px 12px', fontSize: 11 }} onClick={handleCopy}>
              {copied ? 'Copied!' : 'Copy'}
            </button>
            <button className="btn btn-secondary" style={{ padding: '6px 12px', fontSize: 11 }} onClick={handleDownload}>
              Download
            </button>
          </div>
        </div>

        <div className="output-body">
          {tab === 'json' ? (
            <pre>{jsonStr}</pre>
          ) : (
            sqlEntries.length === 0 ? (
              <div className="empty-state">
                <h3>No CASE Statements</h3>
                <p>No enum fields were mapped.</p>
              </div>
            ) : (
              sqlEntries.map(([field, stmt]) => (
                <div key={field} className="sql-block">
                  <div className="sql-field">{field}</div>
                  <pre>{stmt}</pre>
                </div>
              ))
            )
          )}
        </div>
      </div>
    </div>
  );
}
