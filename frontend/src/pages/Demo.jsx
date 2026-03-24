/**
 * Demo.jsx
 * Renders a self-contained demo using hard-coded mock data.
 * Useful for testing the UI without a running backend.
 */
import { useState } from "react";
import PriceChart    from "../components/PriceChart";
import SignalBadge   from "../components/SignalBadge";
import ConfidenceBar from "../components/ConfidenceBar";
import PatternList   from "../components/PatternList";

const MOCK_RESULT = {
  ticker: "AAPL",
  signal: "BUY",
  confidence: 0.72,
  probabilities: { BUY: 0.72, HOLD: 0.20, SELL: 0.08 },
  latest_close: 189.45,
  rsi: 42.3,
  detected_patterns: [[1,1,-1],[1,0,1],[-1,-1,1],[1,1,1],[-1,0,1]],
};

const MOCK_BARS = Array.from({ length: 80 }, (_, i) => {
  const base  = 185 + Math.sin(i * 0.3) * 10 + Math.random() * 4;
  return {
    datetime: new Date(Date.now() - (80 - i) * 15 * 60 * 1000).toISOString(),
    open:  parseFloat((base - 0.5).toFixed(2)),
    high:  parseFloat((base + 1.2).toFixed(2)),
    low:   parseFloat((base - 1.1).toFixed(2)),
    close: parseFloat(base.toFixed(2)),
    volume: Math.floor(500000 + Math.random() * 2000000),
    rsi:   parseFloat((45 + Math.sin(i * 0.2) * 25).toFixed(2)),
  };
});

export default function Demo() {
  const [sig] = useState(MOCK_RESULT.signal);
  return (
    <div style={{ padding: 32, maxWidth: 1000, margin: "0 auto" }}>
      <h2 style={{ color: "#58a6ff", marginBottom: 24, fontFamily: "monospace", letterSpacing: 4 }}>
        DEMO MODE
      </h2>
      <div style={{ marginBottom: 20 }}>
        <SignalBadge signal={sig} />
        <span style={{ marginLeft: 16, color: "#888", fontSize: 13 }}>
          AAPL · Confidence: {(MOCK_RESULT.confidence * 100).toFixed(1)}%
        </span>
      </div>
      <div style={{ marginBottom: 24 }}>
        <ConfidenceBar probabilities={MOCK_RESULT.probabilities} />
      </div>
      <div style={{ marginBottom: 24 }}>
        <PriceChart data={MOCK_BARS} />
      </div>
      <div>
        <PatternList patterns={MOCK_RESULT.detected_patterns} />
      </div>
    </div>
  );
}
