import React from 'react';

interface Props {
  initialValue: string;
  loading: boolean;
  onAnalyze: (sample: string) => void;
}

const DEFAULT_LOG = `{
  "time": 1712234567890,
  "src_ip": "192.168.1.100",
  "src_port": 54321,
  "dst_ip": "10.0.0.50",
  "dst_port": 443,
  "protocol": "TCP",
  "user": "jdoe",
  "process": "chrome.exe",
  "file": "malicious.exe",
  "file_hash": "a1b2c3d4e5f6...",
  "action": "block",
  "severity": "high",
  "message": "Malicious file detected on endpoint"
}`;

export default function LogInput({ initialValue, loading, onAnalyze }: Props) {
  const [value, setValue] = React.useState(initialValue || '');

  return (
    <div className="card">
      <div className="card-title">Paste your normalized JSON log</div>
      <p className="text-sm text-muted mb-16">
        Paste a JSON sample of your normalized log data. The system will analyze its fields and suggest OCSF mappings.
      </p>
      <div className="textarea-wrapper">
        <textarea
          value={value}
          onChange={e => setValue(e.target.value)}
          placeholder={DEFAULT_LOG}
          spellCheck={false}
        />
      </div>
      <div className="flex gap-8 mt-16">
        <button
          className="btn btn-primary"
          onClick={() => onAnalyze(value)}
          disabled={!value.trim() || loading}
        >
          {loading ? <span className="loader" /> : null}
          Analyze Log
        </button>
        <button
          className="btn btn-secondary"
          onClick={() => setValue(DEFAULT_LOG)}
        >
          Load Sample
        </button>
      </div>
    </div>
  );
}
