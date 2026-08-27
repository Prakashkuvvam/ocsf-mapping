import React from 'react';

interface Props {
  current: number;
  steps: string[];
  onStepClick: (step: number) => void;
}

export default function Steps({ current, steps, onStepClick }: Props) {
  return (
    <ul className="steps">
      {steps.map((s, i) => (
        <li
          key={i}
          className={`step ${i === current ? 'active' : ''} ${i < current ? 'completed' : ''}`}
          onClick={() => i <= current && onStepClick(i)}
          style={{ cursor: i <= current ? 'pointer' : 'default' }}
        >
          <span className="step-num">
            {i < current ? '✓' : i + 1}
          </span>
          {s}
        </li>
      ))}
    </ul>
  );
}
