import { useState, useEffect } from "react";
import PriceChart        from "./components/PriceChart";
import SignalBadge       from "./components/SignalBadge";
import ConfidenceBar     from "./components/ConfidenceBar";
import PatternList       from "./components/PatternList";
import PatternProjection from "./components/PatternProjection";
import { useProjection, useStocks, usePredict, useHistory, usePatterns } from "./hooks/useApi";

function Card({ title, children, accent }) {
  return (
    <div style={{
      background:"#0d1117", border:`1px solid ${accent||"#21262d"}`,
      borderRadius:12, padding:"20px 24px",
    }}>
      {title && (
        <p style={{fontSize:11,color:"#555",letterSpacing:3,
          textTransform:"uppercase",fontFamily:"monospace",marginBottom:14}}>
          {title}
        </p>
      )}
      {children}
    </div>
  );
}

function Stat({ label, value, color }) {
  return (
    <div style={{textAlign:"center",padding:"12px 16px",
      background:"#0a0e17",borderRadius:10,border:"1px solid #1a2235"}}>
      <div style={{fontSize:22,fontWeight:700,color:color||"#e6edf3",
        fontFamily:"monospace",letterSpacing:1}}>
        {value ?? <span style={{color:"#444"}}>—</span>}
      </div>
      <div style={{fontSize:10,color:"#555",marginTop:3,
        letterSpacing:2,textTransform:"uppercase"}}>
        {label}
      </div>
    </div>
  );
}

function MatchCards({ ticker }) {
  const { data } = useProjection(ticker, 4);
  const SIG_COLOR = { BUY:"#00c853", HOLD:"#ffd600", SELL:"#ff1744" };
  const SIG_ICON  = { BUY:"▲", HOLD:"◆", SELL:"▼" };

  if (!data?.matches) return (
    <div style={{color:"#444",fontSize:12,textAlign:"center",padding:"40px 0"}}>
      Loading matches…
    </div>
  );

  return (
    <div style={{display:"flex",flexDirection:"column",gap:8,
      overflowY:"auto",maxHeight:280}}>
      {data.matches.map((m, i) => {
        const last   = m.future_pct[m.future_pct.length - 1];
        const mColor = SIG_COLOR[m.outcome];
        return (
          <div key={i} style={{
            background:"#070c14",
            border:`1px solid ${mColor}33`,
            borderLeft:`3px solid ${mColor}`,
            borderRadius:8, padding:"10px 12px",
          }}>
            <div style={{display:"flex",justifyContent:"space-between",
              alignItems:"center",marginBottom:6}}>
              <div style={{fontSize:11,color:"#ccc"}}>
                {m.match_time.slice(0,10)}
              </div>
              <div style={{background:mColor+"22",border:`1px solid ${mColor}55`,
                color:mColor,borderRadius:99,padding:"2px 8px",
                fontSize:10,fontWeight:700}}>
                {SIG_ICON[m.outcome]} {m.outcome}
              </div>
            </div>
            <div style={{fontSize:10,color:"#555",marginBottom:6}}>
              {m.pattern_overlap} Seq2Pat patterns matched
            </div>
            <div style={{display:"flex",alignItems:"center",
              justifyContent:"space-between"}}>
              <div style={{fontSize:10,color:"#555"}}>Similarity</div>
              <div style={{fontSize:13,color:"#ce93d8",fontWeight:700}}>
                {m.similarity}%
              </div>
            </div>
            <div style={{display:"flex",alignItems:"center",
              justifyContent:"space-between",marginTop:4}}>
              <div style={{fontSize:10,color:"#555"}}>What happened</div>
              <div style={{fontSize:12,color:mColor,fontWeight:700}}>
                {last >= 0 ? "+" : ""}{last.toFixed(2)}%
              </div>
            </div>
            {m.shared_patterns?.slice(0,2).map((p,j) => (
              <div key={j} style={{
                marginTop:5,background:"#1a1535",
                border:"1px solid #3d2f6e",borderRadius:5,
                padding:"2px 7px",fontSize:9,
                color:"#9f7aea",fontFamily:"monospace",
                display:"inline-block",marginRight:4,
              }}>
                {p}
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
}

export default function App() {
  const stocks  = useStocks();
  const [ticker, setTicker] = useState("AAPL");
  const { data, loading, error, refresh } = usePredict(ticker);
  const history  = useHistory(ticker, 120);
  const patterns = usePatterns(ticker);
  const [lastUpdate, setLastUpdate] = useState(null);

  useEffect(() => {
    if (data) setLastUpdate(new Date().toLocaleTimeString());
  }, [data]);

  const signalColor = { BUY:"#00c853", HOLD:"#ffd600", SELL:"#ff1744" };
  const sig  = data?.signal || "HOLD";
  const glow = signalColor[sig];

  return (
    <div style={{
      minHeight:"100vh", background:"#060b12", color:"#e6edf3",
      fontFamily:"'IBM Plex Mono', 'Fira Code', monospace",
    }}>

      {/* HEADER */}
      <header style={{
        borderBottom:"1px solid #161b22", padding:"14px 32px",
        display:"flex", alignItems:"center", justifyContent:"space-between",
        background:"#0d1117",
      }}>
        <div style={{display:"flex",alignItems:"center",gap:16}}>
          <select
            value={ticker}
            onChange={e => setTicker(e.target.value)}
            style={{
              background:"#161b22", border:"1px solid #30363d",
              color:"#e6edf3", borderRadius:8, padding:"7px 14px",
              fontSize:13, cursor:"pointer", fontFamily:"inherit", outline:"none",
            }}
          >
            {(stocks.length
              ? stocks
              : ["AAPL","MSFT","GOOGL","TSLA","NVDA","META","AMZN"]
            ).map(s => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          <button
            onClick={refresh}
            disabled={loading}
            style={{
              background: loading ? "#1e2533" : "#1f6feb",
              border:"none", color:"#fff", borderRadius:8,
              padding:"7px 18px", fontSize:12,
              cursor: loading ? "not-allowed" : "pointer",
              letterSpacing:1, fontFamily:"inherit", transition:"background 0.2s",
            }}
          >
            {loading ? "…" : "↻ REFRESH"}
          </button>

          {lastUpdate && (
            <span style={{fontSize:10,color:"#444"}}>Updated {lastUpdate}</span>
          )}
        </div>
      </header>

      {/* MAIN */}
      <main style={{
        maxWidth:1280, margin:"0 auto", padding:"28px 32px",
        display:"grid", gridTemplateColumns:"340px 1fr", gap:20,
      }}>

        {/* LEFT PANEL */}
        <div style={{display:"flex",flexDirection:"column",gap:16}}>

          <Card accent={glow+"44"}>
            <div style={{textAlign:"center",padding:"8px 0 16px"}}>
              <div style={{fontSize:11,color:"#555",letterSpacing:3,
                marginBottom:16,textTransform:"uppercase"}}>
                {ticker} · TRADING SIGNAL
              </div>
              {loading ? (
                <div style={{height:80,display:"flex",alignItems:"center",
                  justifyContent:"center",color:"#444"}}>
                  Analysing…
                </div>
              ) : error ? (
                <div style={{color:"#ff1744",fontSize:12,padding:"20px 0"}}>
                  {error}<br/>
                  <span style={{color:"#555",fontSize:11}}>
                    Is the backend running?
                  </span>
                </div>
              ) : (
                <>
                  <div style={{marginBottom:12}}>
                    <SignalBadge signal={sig}/>
                  </div>
                  <div style={{fontSize:11,color:"#555",marginBottom:20}}>
                    Confidence:{" "}
                    <span style={{color:"#e6edf3",fontWeight:700}}>
                      {data ? (data.confidence*100).toFixed(1)+"%" : "—"}
                    </span>
                  </div>
                  <ConfidenceBar probabilities={data?.probabilities}/>
                </>
              )}
            </div>
          </Card>

          <Card title="Market Snapshot">
            <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:10}}>
              <Stat label="Last Price"
                value={data ? `$${data.latest_close}` : null}
                color="#58a6ff"/>
              <Stat label="RSI"
                value={data?.rsi}
                color={data?.rsi < 30 ? "#29b6f6" : data?.rsi > 70 ? "#ff1744" : "#ffd600"}/>
              <Stat label="Signal"   value={sig}                  color={glow}/>
              <Stat label="Patterns" value={patterns.length||null} color="#ce93d8"/>
            </div>
          </Card>

          {/* <div style={{
            background: "#0d1117", border: "1px solid #21262d",
            borderRadius: 12, padding: "16px",
            display: "flex", flexDirection: "column", gap: 10,
            fontFamily: "monospace",
          }}>
            <div style={{
              fontSize: 10, color: "#555", letterSpacing: 3,
              textTransform: "uppercase", marginBottom: 4
            }}>
              Pattern Matches
            </div>
            <div style={{ fontSize: 11, color: "#666", marginBottom: 15 }}>
              Top historical windows matching current Seq2Pat patterns
            </div>
            <MatchCards ticker={ticker} />
          </div> */}

        </div>

        {/* RIGHT PANEL */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>

          {/* Price chart — full width */}
          <Card title={`${ticker} · 15-MIN PRICE CHART (LAST 120 BARS)`}>
            <PriceChart data={history} />
          </Card>

          {/* Full-width projection chart */}
          <PatternProjection ticker={ticker} />

          {/* All mined patterns */}
          <Card title="All Mined Sequential Patterns">
            {patterns.length > 0 ? (
              <>
                <div style={{ marginBottom: 8, fontSize: 11, color: "#555" }}>
                  {patterns.length} patterns mined via sequential pattern mining
                </div>
                <PatternList patterns={patterns} />
              </>
            ) : (
              <p style={{ color: "#555", fontSize: 13 }}>
                Run <code style={{ color: "#58a6ff" }}>python scripts/mine_patterns.py</code>
              </p>
            )}
          </Card>

        </div>
      </main>

      {/* FOOTER
      <footer style={{
        borderTop:"1px solid #161b22", padding:"14px 32px",
        display:"flex", justifyContent:"space-between", alignItems:"center",
        fontSize:10, color:"#333", background:"#0d1117",
      }}>
        <span>ALPHASCAN · Stock Pattern Trading System</span>
        <span>⚠ Not financial advice · For educational use only</span>
      </footer> */}

    </div>
  );
}