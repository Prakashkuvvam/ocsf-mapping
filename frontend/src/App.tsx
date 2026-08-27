import React from 'react';
import LogInput from './components/LogInput';
import VersionSelector from './components/VersionSelector';
import ClassSelector from './components/ClassSelector';
import FieldMapping from './components/FieldMapping';
import OutputViewer from './components/OutputViewer';
import Steps from './components/Steps';
import type { ParsedField, FieldMapping as Mapping, ClassSuggestion } from './types';

const STEPS = ['Paste Log', 'Configure Schema', 'Review Mappings', 'Generate Output'];

export default function App() {
  const [step, setStep] = React.useState(0);
  const [versions, setVersions] = React.useState<string[]>([]);
  const [version, setVersion] = React.useState('');
  const [logSample, setLogSample] = React.useState('');
  const [parsedFields, setParsedFields] = React.useState<ParsedField[]>([]);
  const [suggestions, setSuggestions] = React.useState<ClassSuggestion[]>([]);
  const [selectedClass, setSelectedClass] = React.useState('');
  const [selectedProfiles, setSelectedProfiles] = React.useState<string[]>([]);
  const [availableProfiles, setAvailableProfiles] = React.useState<string[]>([]);
  const [mappings, setMappings] = React.useState<Mapping[]>([]);
  const [unmapped, setUnmapped] = React.useState<string[]>([]);
  const [outputJSON, setOutputJSON] = React.useState<Record<string, unknown> | null>(null);
  const [outputSQL, setOutputSQL] = React.useState<Record<string, string> | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState('');

  React.useEffect(() => {
    fetch('/api/versions')
      .then(r => r.json())
      .then(d => { setVersions(d.versions); setVersion(d.versions[0] || '1.8.0'); })
      .catch(() => setVersions(['1.8.0', '1.7.0', '1.6.0']));
  }, []);

  React.useEffect(() => {
    if (!selectedClass || !version) return;
    fetch(`/api/${version}/class/${selectedClass}`)
      .then(r => r.json())
      .then(d => setAvailableProfiles(d.class?.profiles || []))
      .catch(() => setAvailableProfiles([]));
  }, [selectedClass, version]);

  const handleAnalyze = async (sample: string) => {
    setLogSample(sample);
    setLoading(true);
    setError('');
    setSelectedClass('');
    setSuggestions([]);
    setSelectedProfiles([]);
    setAvailableProfiles([]);
    try {
      const [anaRes, detRes] = await Promise.all([
        fetch('/api/analyze', { method: 'POST', body: JSON.stringify({ log_sample: sample }), headers: { 'Content-Type': 'application/json' } }).then(r => r.json()),
        fetch('/api/detect-class', { method: 'POST', body: JSON.stringify({ log_sample: sample }), headers: { 'Content-Type': 'application/json' } }).then(r => r.json()),
      ]);
      setParsedFields(anaRes.fields || []);
      setSuggestions(detRes.suggestions || []);
      if (detRes.suggestions?.length > 0) {
        setSelectedClass(detRes.suggestions[0].name);
      }
      setStep(1);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Analysis failed');
    }
    setLoading(false);
  };

  const handleVersionChange = async (v: string) => {
    setVersion(v);
    if (logSample) {
      setLoading(true);
      try {
        const detRes = await fetch(`/api/detect-class/${v}`, { method: 'POST', body: JSON.stringify({ log_sample: logSample }), headers: { 'Content-Type': 'application/json' } }).then(r => r.json());
        setSuggestions(detRes.suggestions || []);
        if (detRes.suggestions?.length > 0) setSelectedClass(detRes.suggestions[0].name);
      } catch { /* ignore */ }
      setLoading(false);
    }
  };

  const handleClassSelect = (clsName: string) => {
    setSelectedClass(clsName);
    setSelectedProfiles([]);
  };

  const handleNextToMapping = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/suggest-mappings', {
        method: 'POST',
        body: JSON.stringify({ version, class_name: selectedClass, profiles: selectedProfiles, fields: parsedFields }),
        headers: { 'Content-Type': 'application/json' },
      });
      const data = await res.json();
      setMappings(data.mappings || []);
      setUnmapped(data.unmapped_fields || []);
      setStep(2);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to generate mappings');
    }
    setLoading(false);
  };

  const handleUpdateMapping = (index: number, updated: Mapping) => {
    const newMaps = [...mappings];
    newMaps[index] = updated;
    setMappings(newMaps);
  };

  const handleGenerateOutput = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/generate-output', {
        method: 'POST',
        body: JSON.stringify({ version, class_name: selectedClass, profiles: selectedProfiles, mappings }),
        headers: { 'Content-Type': 'application/json' },
      });
      const data = await res.json();
      setOutputJSON(data.ocsf_json);
      setOutputSQL(data.sql_case_statements);
      setStep(3);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to generate output');
    }
    setLoading(false);
  };

  return (
    <div>
      <header className="header">
        <div className="container header-inner">
          <span className="logo">OCSF</span>
          <h1>Mapper</h1>
          <span className="subtitle">Map normalized logs to OCSF schema</span>
        </div>
      </header>

      <main className="container">
        <Steps current={step} steps={STEPS} onStepClick={setStep} />

        {error && (
          <div className="card" style={{ borderColor: 'var(--danger)', background: 'rgba(248,113,113,0.05)' }}>
            <p style={{ color: 'var(--danger)', fontSize: 13 }}>{error}</p>
          </div>
        )}

        {step === 0 && (
          <LogInput
            initialValue={logSample}
            loading={loading}
            onAnalyze={handleAnalyze}
          />
        )}

        {step >= 1 && (
          <>
            <div className="grid-2">
              <VersionSelector
                versions={versions}
                selected={version}
                onChange={handleVersionChange}
              />
              <ClassSelector
                suggestions={suggestions}
                selected={selectedClass}
                profiles={availableProfiles}
                selectedProfiles={selectedProfiles}
                loading={loading}
                onClassSelect={handleClassSelect}
                onProfilesChange={setSelectedProfiles}
              />
            </div>

            <div className="card">
              <div className="card-title">Detected Fields ({parsedFields.length})</div>
              <div className="fields-list">
                {parsedFields.map((f, i) => (
                  <span key={i} className="field-tag">
                    <span>{f.name || f.path}</span>
                    <span className="field-type">{f.type}</span>
                    {f.sample && <span className="field-sample">{f.sample}</span>}
                  </span>
                ))}
              </div>
            </div>

            <div style={{ textAlign: 'right', marginBottom: 24 }}>
              <button
                className="btn btn-primary"
                disabled={!selectedClass || loading}
                onClick={handleNextToMapping}
              >
                {loading ? <span className="loader" /> : null}
                Review Mappings &rarr;
              </button>
            </div>
          </>
        )}

        {step === 2 && (
          <>
            <FieldMapping
              mappings={mappings}
              unmapped={unmapped}
              onUpdate={handleUpdateMapping}
            />
            <div style={{ textAlign: 'right', marginTop: 24, marginBottom: 24 }}>
              <button
                className="btn btn-success"
                onClick={handleGenerateOutput}
                disabled={loading}
              >
                {loading ? <span className="loader" /> : null}
                Generate OCSF Output &rarr;
              </button>
            </div>
          </>
        )}

        {step === 3 && outputJSON && (
          <OutputViewer
            json={outputJSON}
            sql={outputSQL || {}}
          />
        )}
      </main>
    </div>
  );
}
