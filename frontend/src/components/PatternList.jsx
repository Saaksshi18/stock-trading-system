const LABEL = {"1":"UP","-1":"DOWN","0":"FLAT","2":"OVERSOLD","3":"OVERBOUGHT"};
const COLOR = {"1":"#00c853","-1":"#ff1744","0":"#888","2":"#29b6f6","3":"#ce93d8"};

function Chip({ pattern }) {
  return (
    <div style={{display:"inline-flex",alignItems:"center",gap:4,
      background:"#1a2235",border:"1px solid #2a3347",borderRadius:8,
      padding:"4px 10px",fontSize:11,fontFamily:"monospace"}}>
      {pattern.map((s,i)=>(
        <span key={i} style={{display:"flex",alignItems:"center",gap:4}}>
          <span style={{color:COLOR[String(s)]||"#ccc"}}>{LABEL[String(s)]||s}</span>
          {i<pattern.length-1 && <span style={{color:"#444"}}>→</span>}
        </span>
      ))}
    </div>
  );
}

export default function PatternList({ patterns }) {
  if (!patterns||patterns.length===0)
    return <p style={{color:"#555",fontSize:13}}>No patterns detected yet.</p>;
  return (
    <div style={{display:"flex",flexWrap:"wrap",gap:8}}>
      {patterns.slice(0,15).map((p,i)=><Chip key={i} pattern={p}/>)}
    </div>
  );
}
