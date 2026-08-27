import React from 'react';
import type { ClassSuggestion } from '../types';

interface Props {
  suggestions: ClassSuggestion[];
  selected: string;
  profiles: string[];
  selectedProfiles: string[];
  loading: boolean;
  onClassSelect: (name: string) => void;
  onProfilesChange: (profiles: string[]) => void;
}

export default function ClassSelector({
  suggestions,
  selected,
  profiles,
  selectedProfiles,
  loading,
  onClassSelect,
  onProfilesChange,
}: Props) {
  const handleProfileToggle = (p: string) => {
    onProfilesChange(
      selectedProfiles.includes(p)
        ? selectedProfiles.filter(x => x !== p)
        : [...selectedProfiles, p]
    );
  };

  const suggestion = suggestions.find(s => s.name === selected);
  const confidence = suggestion?.confidence ?? 0;

  return (
    <div className="card">
      <div className="card-title">Event Class</div>
      {loading ? (
        <div className="flex items-center gap-8">
          <span className="loader" />
          <span className="text-sm text-muted">Detecting class...</span>
        </div>
      ) : suggestions.length === 0 ? (
        <p className="text-sm text-muted">Paste a log sample to auto-detect the event class.</p>
      ) : (
        <>
          <select
            value={selected}
            onChange={e => onClassSelect(e.target.value)}
            style={{ width: '100%' }}
          >
            {suggestions.map(s => (
              <option key={s.name} value={s.name}>
                {s.caption} ({s.name}) - {(s.confidence * 100).toFixed(0)}%
              </option>
            ))}
          </select>

          {suggestion && (
            <div className="mt-8">
              <div className="flex items-center gap-8">
                <span className="text-sm text-muted">Confidence:</span>
                <div className="confidence-bar">
                  <div className="confidence-bar-fill" style={{ width: `${confidence * 100}%` }} />
                </div>
                <span className="text-sm" style={{ color: confidence > 0.7 ? 'var(--success)' : 'var(--warning)' }}>
                  {(confidence * 100).toFixed(0)}%
                </span>
              </div>
              <p className="text-sm text-muted mt-8">{suggestion.description}</p>
            </div>
          )}

          {profiles.length > 0 && (
            <div className="profile-section">
              <div className="section-label">Profiles</div>
              <div className="checkbox-group">
                {profiles.map(p => (
                  <label key={p} className="checkbox-label">
                    <input
                      type="checkbox"
                      checked={selectedProfiles.includes(p)}
                      onChange={() => handleProfileToggle(p)}
                    />
                    {p}
                  </label>
                ))}
              </div>
              <p className="text-sm text-muted mt-8">Enable profiles to add profile-specific attributes.</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
