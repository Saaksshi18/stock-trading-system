export default function ConfidenceBar({ probabilities }) {
  if (!probabilities) return null;
  const items = [
    { label:"BUY",  val: probabilities.BUY  || 0, color:"#00c853" },
    { label:"HOLD", val: probabilities.HOLD || 0, color:"#ffd600" },
    { label:"SELL", val: probabilities.SELL || 0, color:"#ff1744" },
  ];
  return (
    <div style={{display:"flex",flexDirection:"column",gap:10}}>
      {items.map(({label,val,color}) => (
        <div key={label} style={{display:"flex",alignItems:"center",gap:12}}>
          <span style={{width:36,fontSize:11,color:"#888",fontFamily:"monospace"}}>{label}</span>
          <div style={{flex:1,height:6,background:"#1e2533",borderRadius:99,overflow:"hidden"}}>
            <div style={{height:"100%",width:`${(val*100).toFixed(1)}%`,
              background:color,borderRadius:99,transition:"width 0.7s ease"}}/>
          </div>
          <span style={{width:44,fontSize:11,color:"#ccc",fontFamily:"monospace",textAlign:"right"}}>
            {(val*100).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
