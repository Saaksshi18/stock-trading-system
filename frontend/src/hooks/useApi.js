import { useState, useEffect, useCallback } from "react";

const BASE = "http://localhost:8000";

export function useStocks() {
  const [stocks, setStocks] = useState([]);
  useEffect(() => {
    fetch(`${BASE}/stocks`)
      .then(r => r.json())
      .then(setStocks)
      .catch(() => setStocks([]));
  }, []);
  return stocks;
}

export function usePredict(ticker) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const run = useCallback(() => {
    if (!ticker) return;
    setLoading(true);
    setError(null);
    fetch(`${BASE}/predict/${ticker}`)
      .then(r => { if (!r.ok) throw new Error(r.statusText); return r.json(); })
      .then(d => { setData(d); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, [ticker]);

  useEffect(() => { run(); }, [run]);
  return { data, loading, error, refresh: run };
}

export function useHistory(ticker, bars = 120) {
  const [barsData, setBars] = useState([]);
  useEffect(() => {
    if (!ticker) return;
    fetch(`${BASE}/history/${ticker}?bars=${bars}`)
      .then(r => r.json())
      .then(d => setBars(d.bars || []))
      .catch(() => setBars([]));
  }, [ticker, bars]);
  return barsData;
}

export function usePatterns(ticker) {
  const [patterns, setPatterns] = useState([]);
  useEffect(() => {
    if (!ticker) return;
    fetch(`${BASE}/patterns/${ticker}`)
      .then(r => r.json())
      .then(d => setPatterns(d.patterns || []))
      .catch(() => setPatterns([]));
  }, [ticker]);
  return patterns;
}


export function useProjection(ticker, horizon) {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!ticker) return;
    setLoading(true);
    fetch(`${BASE}/projection/${ticker}?horizon=${horizon}`)
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, [ticker, horizon]);

  return { data, loading };
}