import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts'

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-3 shadow-xl">
        <p className="text-xs text-slate-400">{label}</p>
        <p className="text-sm font-medium text-cyan-400">
          累计: ${payload[0]?.value?.toFixed(2)}
        </p>
        {payload[1] && (
          <p className={`text-sm font-medium ${
            payload[1].value >= 0 ? 'text-emerald-400' : 'text-red-400'
          }`}>
            当日: ${payload[1]?.value?.toFixed(2)}
          </p>
        )}
      </div>
    )
  }
  return null
}

export default function PnLChart({ data }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-500">
        暂无数据
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart data={data} margin={{ top: 5, right: 5, left: 0, bottom: 5 }}>
        <defs>
          <linearGradient id="colorPnl" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
        <XAxis
          dataKey="date"
          tick={{ fill: '#64748b', fontSize: 11 }}
          tickLine={false}
          axisLine={{ stroke: '#334155' }}
        />
        <YAxis
          tick={{ fill: '#64748b', fontSize: 11 }}
          tickLine={false}
          axisLine={{ stroke: '#334155' }}
          tickFormatter={(v) => `$${v}`}
        />
        <Tooltip content={<CustomTooltip />} />
        <Area
          type="monotone"
          dataKey="cumulative_pnl"
          stroke="#06b6d4"
          strokeWidth={2}
          fill="url(#colorPnl)"
          name="cumulative"
        />
        <Area
          type="monotone"
          dataKey="pnl"
          stroke="#8b5cf6"
          strokeWidth={1}
          fill="none"
          strokeDasharray="3 3"
          name="daily"
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
