import {
  ComposedChart, Line, Bar, XAxis, YAxis, Tooltip,
  CartesianGrid, ResponsiveContainer
} from "recharts";

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0]?.payload;
  return (
    <div style={{
      background:"#0d1117", border:"1px solid #2a3347",
      borderRadius:8, padding:"10px 14px", fontSize:11,
      fontFamily:"monospace"
    }}>
      <p style={{ color: "#888", marginBottom: 4 }}>
        {d?.datetime ? (() => {
          const dt = new Date(d.datetime);
          const month = (dt.getMonth() + 1).toString().padStart(2, "0");
          const day = dt.getDate().toString().padStart(2, "0");
          const hour = dt.getHours().toString().padStart(2, "0");
          const min = dt.getMinutes().toString().padStart(2, "0");
          return `${month}/${day} ${hour}:${min}`;
        })() : ""}
      </p>
      <p style={{color:"#58a6ff"}}>Close: ${d?.close?.toFixed(2)}</p>
      <p style={{color:"#888", marginBottom:4}}>
  {d?.datetime ? (() => {
    const dt = new Date(d.datetime);
    const month = (dt.getUTCMonth()+1).toString().padStart(2,"0");
    const day   = dt.getUTCDate().toString().padStart(2,"0");
    const hour  = dt.getUTCHours().toString().padStart(2,"0");
    const min   = dt.getUTCMinutes().toString().padStart(2,"0");
    return `${month}/${day} ${hour}:${min} UTC`;
  })() : ""}
</p>
      {d?.rsi > 0 && <p style={{color:"#ffd600"}}>RSI: {d.rsi.toFixed(1)}</p>}
    </div>
  );
};

export default function PriceChart({ data }) {
  if (!data || data.length === 0) {
    return (
      <div style={{
        height:280, display:"flex", alignItems:"center",
        justifyContent:"center", color:"#444", fontSize:13
      }}>
        No price data available
      </div>
    );
  }

  // Format datetime for x-axis label
  const formatted = data.map((d, i) => ({
  ...d,
  time: (() => {
    if (!d.datetime) return String(i);
    const dt = new Date(d.datetime);
    const month = (dt.getUTCMonth()+1).toString().padStart(2,"0");
    const day   = dt.getUTCDate().toString().padStart(2,"0");
    const hour  = dt.getUTCHours().toString().padStart(2,"0");
    const min   = dt.getUTCMinutes().toString().padStart(2,"0");
    return `${month}/${day} ${hour}:${min}`;
  })(),
}));

  return (
    <ResponsiveContainer width="100%" height={280}>
      <ComposedChart data={formatted} margin={{top:4, right:8, left:0, bottom:0}}>
        <CartesianGrid stroke="#1e2533" strokeDasharray="3 3"/>
        <XAxis
          dataKey="time"
          tick={{ fill: "#555", fontSize: 9 }}
          interval={Math.floor(formatted.length / 8)}
          angle={-35}
          textAnchor="end"
          height={45}
        />
        <YAxis
          yAxisId="price"
          orientation="right"
          tick={{fill:"#555", fontSize:10}}
          domain={["auto","auto"]}
          tickFormatter={v => `$${v.toFixed(0)}`}
        />
        <YAxis
          yAxisId="vol"
          orientation="left"
          tick={{fill:"#333", fontSize:9}}
          tickFormatter={v => `${(v/1e6).toFixed(1)}M`}
        />
        <Tooltip content={<CustomTooltip/>}/>
        <Bar
          yAxisId="vol"
          dataKey="volume"
          fill="#1e2d3d"
          opacity={0.6}
        />
        <Line
          yAxisId="price"
          type="monotone"
          dataKey="close"
          stroke="#58a6ff"
          strokeWidth={1.8}
          dot={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}