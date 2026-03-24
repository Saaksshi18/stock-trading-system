import { useState } from "react";
import { useProjection } from "../hooks/useApi";

const HORIZONS = [
  { label:"15 min",  bars:1,  desc:"next 15 minutes" },
  { label:"1 hour",  bars:4,  desc:"next 1 hour"     },
  { label:"2 hours", bars:8,  desc:"next 2 hours"    },
  { label:"4 hours", bars:16, desc:"next 4 hours"    },
  { label:"8 hours", bars:32, desc:"next 8 hours"    },
  { label:"1 day",   bars:96, desc:"next trading day"},
];

const SIG_COLOR = { BUY:"#00c853", HOLD:"#ffd600", SELL:"#ff1744" };
const SIG_ICON  = { BUY:"▲", HOLD:"◆", SELL:"▼" };
const SIG_TEXT  = {
  BUY:  "Pattern suggests price will likely RISE",
  HOLD: "Pattern suggests price will likely stay FLAT",
  SELL: "Pattern suggests price will likely FALL",
};

function MiniBar({ pct }) {
  const color = pct > 0 ? "#00c853" : pct < 0 ? "#ff1744" : "#ffd600";
  const w     = Math.min(Math.abs(pct) * 25, 100);
  return (
    <div style={{ display:"flex", alignItems:"center", gap:6 }}>
      <div style={{ width:70, height:5, background:"#1e2533",
        borderRadius:99, overflow:"hidden", flexShrink:0 }}>
        <div style={{ height:"100%", width:`${w}%`, background:color,
          borderRadius:99, marginLeft: pct<0 ? `${100-w}%` : 0 }}/>
      </div>
      <span style={{ fontSize:11, color, fontFamily:"monospace", minWidth:50 }}>
        {pct>=0?"+":""}{pct.toFixed(2)}%
      </span>
    </div>
  );
}

function ProjectionChart({ history, consensus, lastPrice, direction, horizonDesc }) {
  if (!history?.length || !consensus?.length) return null;

  const dColor = SIG_COLOR[direction];
  const W=580, H=220, PL=58, PR=24, PT=16, PB=44;
  const IW = W-PL-PR, IH = H-PT-PB;

  const histPrices  = history.map(h => h.price);
  const projPrices  = consensus.map(p => lastPrice*(1+p/100));
  const projDisplay = projPrices.length === 1
    ? [lastPrice, projPrices[0]]
    : projPrices;

  const allPrices = [...histPrices, ...projDisplay];
  const minP = Math.min(...allPrices)*0.9985;
  const maxP = Math.max(...allPrices)*1.0015;
  const total = histPrices.length + projDisplay.length;

  const xS = i => PL + (i/(total-1))*IW;
  const yS = p => PT + IH - ((p-minP)/(maxP-minP))*IH;

  const histPath = histPrices.map((p,i) =>
    `${i===0?"M":"L"}${xS(i).toFixed(1)},${yS(p).toFixed(1)}`
  ).join(" ");

  const pStart = histPrices.length - 1;
  const projPathPoints = [
    {x: xS(pStart), y: yS(lastPrice)},
    ...projDisplay.map((p,i) => ({x: xS(pStart+i+1), y: yS(p)}))
  ];
  const projPath = projPathPoints.map((pt,i) =>
    `${i===0?"M":"L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`
  ).join(" ");

  const upper = projDisplay.map(p => p*1.004);
  const lower = projDisplay.map(p => p*0.996);
  const bandPoints = [
    {x: xS(pStart), y: yS(lastPrice)},
    ...upper.map((p,i) => ({x:xS(pStart+i+1), y:yS(p)})),
    ...lower.map((p,i) => {
      const ri = lower.length-1-i;
      return {x:xS(pStart+ri+1), y:yS(lower[ri])};
    }),
    {x: xS(pStart), y: yS(lastPrice)}
  ];
  const bandPath = bandPoints.map((pt,i) =>
    `${i===0?"M":"L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`
  ).join(" ") + " Z";

  const yTicks = [minP, (minP+maxP)/2, maxP];
  const divX   = xS(pStart).toFixed(1);
  const endX   = xS(total-1).toFixed(1);
  const endY   = yS(projDisplay[projDisplay.length-1]).toFixed(1);
  const nowY   = yS(lastPrice).toFixed(1);
  const priceDiff = projDisplay[projDisplay.length-1] - lastPrice;
  const arrow  = priceDiff > 0 ? "↑" : priceDiff < 0 ? "↓" : "→";

  return (
    <div style={{ background:"#070c14", borderRadius:10,
      border:"1px solid #1a2235", padding:"14px 10px 8px" }}>
      <div style={{ display:"flex", gap:20, marginBottom:10,
        paddingLeft:PL-10, fontSize:11, color:"#777",
        fontFamily:"monospace", flexWrap:"wrap" }}>
        <span style={{ display:"flex", alignItems:"center", gap:6 }}>
          <span style={{ width:22, height:2.5, background:"#58a6ff",
            display:"inline-block", borderRadius:2 }}/>
          Actual price history
        </span>
        <span style={{ display:"flex", alignItems:"center", gap:6 }}>
          <span style={{ width:22, height:0, display:"inline-block",
            borderTop:`2.5px dashed ${dColor}` }}/>
          Projected path ({horizonDesc})
        </span>
        <span style={{ display:"flex", alignItems:"center", gap:6 }}>
          <span style={{ width:12, height:12, display:"inline-block",
            background:dColor+"25", border:`1px solid ${dColor}44`,
            borderRadius:2 }}/>
          Uncertainty zone
        </span>
      </div>

      <svg width="100%" viewBox={`0 0 ${W} ${H}`}
        style={{ overflow:"visible", display:"block" }}>
        {yTicks.map((p,i) => (
          <g key={i}>
            <line x1={PL} y1={yS(p).toFixed(1)}
              x2={W-PR} y2={yS(p).toFixed(1)}
              stroke="#161e2c" strokeWidth="1"/>
            <text x={PL-8} y={(yS(p)+4).toFixed(1)}
              textAnchor="end" fill="#4a5568" fontSize="10"
              fontFamily="monospace">
              ${p.toFixed(2)}
            </text>
          </g>
        ))}
        <line x1={divX} y1={PT} x2={divX} y2={H-PB+8}
          stroke="#2d3748" strokeWidth="1.5" strokeDasharray="4 3"/>
        <path d={bandPath} fill={dColor} fillOpacity="0.1" stroke="none"/>
        <path d={[
          {x:xS(pStart),y:yS(lastPrice)},
          ...upper.map((p,i)=>({x:xS(pStart+i+1),y:yS(p)}))
        ].map((pt,i)=>`${i===0?"M":"L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ")}
          fill="none" stroke={dColor} strokeWidth="0.5"
          strokeOpacity="0.3" strokeDasharray="3 3"/>
        <path d={[
          {x:xS(pStart),y:yS(lastPrice)},
          ...lower.map((p,i)=>({x:xS(pStart+i+1),y:yS(p)}))
        ].map((pt,i)=>`${i===0?"M":"L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ")}
          fill="none" stroke={dColor} strokeWidth="0.5"
          strokeOpacity="0.3" strokeDasharray="3 3"/>
        <path d={histPath} fill="none" stroke="#58a6ff"
          strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        <path d={projPath} fill="none" stroke={dColor}
          strokeWidth="2.5" strokeDasharray="6 3"
          strokeLinecap="round" strokeLinejoin="round"/>
        {projPathPoints.slice(1).map((pt,i) => (
          <circle key={i} cx={pt.x.toFixed(1)} cy={pt.y.toFixed(1)}
            r="3" fill={dColor} fillOpacity="0.6"
            stroke="#070c14" strokeWidth="1"/>
        ))}
        <circle cx={divX} cy={nowY}
          r="5" fill="#070c14" stroke="#58a6ff" strokeWidth="2"/>
        <circle cx={divX} cy={nowY} r="2" fill="#58a6ff"/>
        <circle cx={endX} cy={endY}
          r="6" fill={dColor} stroke="#070c14" strokeWidth="2"/>
        <text x={endX} y={(parseFloat(endY)-12).toFixed(1)}
          textAnchor="middle" fill={dColor} fontSize="11"
          fontFamily="monospace" fontWeight="bold">
          {arrow}${projDisplay[projDisplay.length-1].toFixed(2)}
        </text>
        <text x={PL} y={H-PB+22}
          textAnchor="middle" fill="#4a5568" fontSize="9"
          fontFamily="monospace">
          {history[0]?.time?.slice(5,16).replace("T"," ")}
        </text>
        <text x={divX} y={H-PB+22}
          textAnchor="middle" fill="#aaa" fontSize="10"
          fontFamily="monospace" fontWeight="bold">
          NOW
        </text>
        <text x={endX} y={H-PB+22}
          textAnchor="middle" fill={dColor} fontSize="9"
          fontFamily="monospace">
          {horizonDesc}
        </text>
        <text x={(PL + parseFloat(divX))/2} y={PT+12}
          textAnchor="middle" fill="#2d3748" fontSize="9"
          fontFamily="monospace" letterSpacing="2">
          PAST
        </text>
        <text x={(parseFloat(divX) + W-PR)/2} y={PT+12}
          textAnchor="middle" fill={dColor} fontSize="9"
          fontFamily="monospace" letterSpacing="2" fillOpacity="0.6">
          PROJECTED
        </text>
      </svg>
    </div>
  );
}

export default function PatternProjection({ ticker }) {
  const [hIdx, setHIdx] = useState(1);
  const horizon         = HORIZONS[hIdx].bars;
  const horizonDesc     = HORIZONS[hIdx].desc;
  const { data, loading, error } = useProjection(ticker, horizon);

  const consensus      = data?.consensus || [];
  const lastPct        = consensus[consensus.length-1] ?? 0;
  const direction      = lastPct > 0.5 ? "BUY" : lastPct < -0.5 ? "SELL" : "HOLD";
  const dColor         = SIG_COLOR[direction];
  const lastPrice      = data?.last_price || 0;
  const projectedPrice = lastPrice * (1 + lastPct/100);
  const priceChange    = projectedPrice - lastPrice;

  return (
    <div style={{ background:"#0d1117", border:"1px solid #21262d",
      borderRadius:12, padding:"20px 24px", fontFamily:"monospace" }}>

      <div style={{ display:"flex", alignItems:"flex-start",
        justifyContent:"space-between", marginBottom:16,
        flexWrap:"wrap", gap:10 }}>
        <div>
          <div style={{ fontSize:11, color:"#555", letterSpacing:3,
            textTransform:"uppercase", marginBottom:4 }}>
            Seq2Pat Pattern Projection · {ticker}
          </div>
          <div style={{ fontSize:12, color:"#555" }}>
            Uses Seq2Pat patterns to find historical matches and project price path
          </div>
        </div>
        <div style={{ display:"flex", gap:5, flexWrap:"wrap" }}>
          {HORIZONS.map((h,i) => (
            <button key={i} onClick={() => setHIdx(i)} style={{
              background: i===hIdx ? "#1f6feb" : "#0d1117",
              border: `1px solid ${i===hIdx?"#1f6feb":"#30363d"}`,
              color: i===hIdx ? "#fff" : "#666",
              borderRadius:6, padding:"5px 11px", fontSize:11,
              cursor:"pointer", fontFamily:"monospace",
            }}>
              {h.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div style={{ height:220, display:"flex", flexDirection:"column",
          alignItems:"center", justifyContent:"center",
          color:"#444", fontSize:13, gap:10 }}>
          <div style={{ width:32, height:32, border:"2px solid #1f6feb",
            borderTopColor:"transparent", borderRadius:"50%",
            animation:"spin 0.8s linear infinite" }}/>
          Searching {ticker} historical patterns…
          <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
        </div>
      ) : error ? (
        <div style={{ height:180, display:"flex", alignItems:"center",
          justifyContent:"center", color:"#ff1744", fontSize:12,
          textAlign:"center", padding:20 }}>
          Backend error — check http://localhost:8000/projection/{ticker}
        </div>
      ) : !data ? (
        <div style={{ height:180, display:"flex", alignItems:"center",
          justifyContent:"center", color:"#444", fontSize:13 }}>
          No data available
        </div>
      ) : (
        <div>
          <div style={{ background: dColor+"15",
            border: `1px solid ${dColor}44`, borderRadius:8,
            padding:"12px 16px", marginBottom:14,
            display:"flex", alignItems:"center", gap:12 }}>
            <span style={{ fontSize:22, color:dColor }}>
              {SIG_ICON[direction]}
            </span>
            <div>
              <div style={{ fontSize:13, color:dColor,
                fontWeight:700, marginBottom:2 }}>
                {SIG_TEXT[direction]}
              </div>
              <div style={{ fontSize:11, color:"#666" }}>
                Based on {data.matched_patterns} active Seq2Pat patterns
                matched against {data.total_patterns} total ·
                Projected over {horizonDesc}
              </div>
            </div>
          </div>

          <div style={{ display:"grid",
            gridTemplateColumns:"repeat(4,1fr)",
            gap:10, marginBottom:14 }}>
            {[
              ["Current price",  `$${lastPrice.toFixed(2)}`,  "#58a6ff"],
              ["Projected price",`$${projectedPrice.toFixed(2)}`, dColor],
              ["Expected move",  `${lastPct>=0?"+":""}${lastPct.toFixed(2)}%`, dColor],
              ["Price change",   `${priceChange>=0?"+":""}$${Math.abs(priceChange).toFixed(2)}`, dColor],
            ].map(([l,v,c]) => (
              <div key={l} style={{ background:"#070c14", borderRadius:8,
                padding:"10px 12px", border:"1px solid #1a2235",
                textAlign:"center" }}>
                <div style={{ fontSize:9, color:"#555", letterSpacing:2,
                  textTransform:"uppercase", marginBottom:5 }}>{l}</div>
                <div style={{ fontSize:15, fontWeight:700, color:c }}>{v}</div>
              </div>
            ))}
          </div>

          <ProjectionChart
            history={data.history}
            consensus={consensus}
            lastPrice={lastPrice}
            horizon={horizon}
            direction={direction}
            horizonDesc={horizonDesc}
          />

          {/* <div style={{ marginTop:14, background:"#070c14",
            border:"1px solid #1a2235", borderRadius:8,
            padding:"12px 16px", fontSize:11, color:"#555",
            lineHeight:1.7 }}>
            <span style={{ color:"#888", fontWeight:700 }}>
              How to read this:
            </span>
            {" "}Blue line = real price history. Dashed line = where price is
            projected to go based on Seq2Pat pattern matching.
            Shaded zone = uncertainty range.
          </div> */}

          {data.active_patterns?.length > 0 && (
            <div style={{ marginTop:14, background:"#070c14",
              border:"1px solid #2a1f4e", borderRadius:8,
              padding:"12px 16px" }}>
              <div style={{ fontSize:10, color:"#ce93d8", letterSpacing:3,
                textTransform:"uppercase", marginBottom:8 }}>
                Seq2Pat Patterns Active Right Now
                ({data.matched_patterns} of {data.total_patterns})
              </div>
              <div style={{ fontSize:11, color:"#666", marginBottom:10 }}>
                These patterns were found in the last 20 bars and
                used to find matching historical windows
              </div>
              <div style={{ display:"flex", flexWrap:"wrap", gap:6 }}>
                {data.active_patterns.map((p,i) => (
                  <div key={i} style={{ background:"#1a1535",
                    border:"1px solid #3d2f6e", borderRadius:6,
                    padding:"4px 10px", fontSize:10,
                    color:"#ce93d8", fontFamily:"monospace" }}>
                    {p}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div style={{ marginTop:14 }}>
            <div style={{ fontSize:10, color:"#555", letterSpacing:3,
              textTransform:"uppercase", marginBottom:10 }}>
              Top 3 Historical Windows With Same Seq2Pat Patterns
            </div>
            <div style={{ display:"flex", flexDirection:"column", gap:8 }}>
              {data.matches.map((m,i) => {
                const last   = m.future_pct[m.future_pct.length-1];
                const mColor = SIG_COLOR[m.outcome];
                return (
                  <div key={i} style={{ background:"#070c14",
                    border:`1px solid ${mColor}33`,
                    borderLeft:`3px solid ${mColor}`,
                    borderRadius:8, padding:"12px 16px" }}>
                    <div style={{ display:"flex", alignItems:"center",
                      justifyContent:"space-between",
                      flexWrap:"wrap", gap:10 }}>
                      <div style={{ display:"flex",
                        alignItems:"center", gap:12 }}>
                        <div style={{ width:26, height:26,
                          borderRadius:6, background:mColor+"22",
                          display:"flex", alignItems:"center",
                          justifyContent:"center", fontSize:12,
                          color:mColor, fontWeight:700,
                          flexShrink:0 }}>
                          {i+1}
                        </div>
                        <div>
                          <div style={{ fontSize:12, color:"#ccc",
                            marginBottom:2 }}>
                            Pattern match from {m.match_time.slice(0,10)}
                          </div>
                          <div style={{ fontSize:10, color:"#555" }}>
                            {m.pattern_overlap} Seq2Pat patterns matched ·
                            price went{" "}
                            <span style={{color:mColor}}>
                              {m.outcome==="BUY"?"UP":
                               m.outcome==="SELL"?"DOWN":"SIDEWAYS"}
                            </span>
                          </div>
                        </div>
                      </div>
                      <div style={{ display:"flex",
                        alignItems:"center", gap:16 }}>
                        <div style={{ textAlign:"right" }}>
                          <div style={{ fontSize:9, color:"#555",
                            letterSpacing:2,
                            textTransform:"uppercase" }}>
                            Pattern overlap
                          </div>
                          <div style={{ fontSize:14, color:"#ce93d8",
                            fontWeight:700 }}>
                            {m.pattern_overlap} patterns
                          </div>
                        </div>
                        <div>
                          <div style={{ fontSize:9, color:"#555",
                            letterSpacing:2, textTransform:"uppercase",
                            marginBottom:3 }}>
                            What happened next
                          </div>
                          <MiniBar pct={last}/>
                        </div>
                        <div style={{ background:mColor+"22",
                          border:`1px solid ${mColor}55`,
                          color:mColor, borderRadius:99,
                          padding:"4px 14px", fontSize:11,
                          fontWeight:700, letterSpacing:2,
                          minWidth:50, textAlign:"center" }}>
                          {SIG_ICON[m.outcome]} {m.outcome}
                        </div>
                      </div>
                    </div>
                    {m.shared_patterns?.length > 0 && (
                      <div style={{ marginTop:10, display:"flex",
                        flexWrap:"wrap", gap:5 }}>
                        {m.shared_patterns.map((p,j) => (
                          <span key={j} style={{ background:"#1a1535",
                            border:"1px solid #3d2f6e", borderRadius:5,
                            padding:"2px 8px", fontSize:10,
                            color:"#9f7aea", fontFamily:"monospace" }}>
                            {p}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div style={{ marginTop:12, fontSize:10, color:"#333",
            borderTop:"1px solid #1a2235", paddingTop:10 }}>
            Not financial advice · Seq2Pat pattern similarity does not
            guarantee future price movement ·
            Based on {ticker} historical data from past 60 days
          </div>
        </div>
      )}
    </div>
  );
}