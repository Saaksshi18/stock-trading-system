export default function SignalBadge({ signal }) {
  const cfg = {
    BUY:  { bg: "#00c853", shadow: "0 0 20px rgba(0,200,83,0.5)",   icon: "▲" },
    SELL: { bg: "#ff1744", shadow: "0 0 20px rgba(255,23,68,0.5)",  icon: "▼" },
    HOLD: { bg: "#ffd600", shadow: "0 0 20px rgba(255,214,0,0.5)",  icon: "◆" },
  };
  const c = cfg[signal] || cfg.HOLD;
  return (
    <div style={{ display:"inline-flex", alignItems:"center", gap:8,
      padding:"6px 20px", borderRadius:99, background:`${c.bg}22`,
      border:`1.5px solid ${c.bg}88`, boxShadow:c.shadow, color:c.bg,
      fontWeight:800, fontSize:18, letterSpacing:4, textTransform:"uppercase" }}>
      <span style={{fontSize:12}}>{c.icon}</span>{signal}
    </div>
  );
}
