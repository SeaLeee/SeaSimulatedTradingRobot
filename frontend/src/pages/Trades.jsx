import { useState, useEffect } from 'react'
import { RefreshCw, Download, Filter } from 'lucide-react'
import { getTrades, getTradeSummary, getRobots } from '../api/client'

export default function Trades() {
  const [trades, setTrades] = useState([])
  const [summary, setSummary] = useState(null)
  const [robots, setRobots] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    robot_id: '', symbol: '', status: '', days: 30
  })

  const fetchData = async () => {
    setLoading(true)
    try {
      const params = {}
      if (filters.robot_id) params.robot_id = filters.robot_id
      if (filters.symbol) params.symbol = filters.symbol
      if (filters.status) params.status = filters.status
      params.days = filters.days

      const [tradeRes, sumRes, robRes] = await Promise.all([
        getTrades(params),
        getTradeSummary(filters.days),
        getRobots(),
      ])
      setTrades(tradeRes.data)
      setSummary(sumRes.data)
      setRobots(robRes.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [filters.days])

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">交易记录</h1>
        <button onClick={fetchData}
          className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800">
          <RefreshCw className="w-5 h-5" />
        </button>
      </div>

      {/* Summary */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
            <p className="text-sm text-slate-400">总交易</p>
            <p className="text-xl font-bold text-white">{summary.total_trades}</p>
          </div>
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
            <p className="text-sm text-slate-400">总盈亏</p>
            <p className={`text-xl font-bold ${summary.total_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              ${summary.total_pnl?.toFixed(2)}
            </p>
          </div>
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
            <p className="text-sm text-slate-400">胜率</p>
            <p className="text-xl font-bold text-amber-400">
              {(summary.win_rate * 100).toFixed(1)}%
            </p>
          </div>
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-4">
            <p className="text-sm text-slate-400">平均盈亏</p>
            <p className={`text-xl font-bold ${summary.avg_pnl_per_trade >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              ${summary.avg_pnl_per_trade?.toFixed(2)}
            </p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-center bg-slate-900 rounded-xl border border-slate-800 px-4 py-3">
        <Filter className="w-4 h-4 text-slate-400" />
        <select
          value={filters.robot_id}
          onChange={(e) => setFilters({ ...filters, robot_id: e.target.value })}
          className="bg-slate-800 border border-slate-700 rounded px-2.5 py-1.5 text-sm text-white"
        >
          <option value="">所有机器人</option>
          {robots.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
        <input
          type="text" placeholder="品种代码"
          value={filters.symbol}
          onChange={(e) => setFilters({ ...filters, symbol: e.target.value })}
          className="bg-slate-800 border border-slate-700 rounded px-2.5 py-1.5 text-sm text-white w-28"
        />
        <select
          value={filters.status}
          onChange={(e) => setFilters({ ...filters, status: e.target.value })}
          className="bg-slate-800 border border-slate-700 rounded px-2.5 py-1.5 text-sm text-white"
        >
          <option value="">所有状态</option>
          <option value="executed">已执行</option>
          <option value="pending">待执行</option>
          <option value="cancelled">已取消</option>
        </select>
        <select
          value={filters.days}
          onChange={(e) => setFilters({ ...filters, days: +e.target.value })}
          className="bg-slate-800 border border-slate-700 rounded px-2.5 py-1.5 text-sm text-white"
        >
          <option value="7">近 7 天</option>
          <option value="30">近 30 天</option>
          <option value="90">近 90 天</option>
          <option value="365">近 1 年</option>
        </select>
        <button onClick={fetchData}
          className="px-3 py-1.5 bg-cyan-600 text-white rounded text-sm hover:bg-cyan-500">
          筛选
        </button>
      </div>

      {/* Table */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 bg-slate-800/30">
                <th className="text-left py-3 px-4">ID</th>
                <th className="text-left py-3 px-2">时间</th>
                <th className="text-left py-3 px-2">品种</th>
                <th className="text-left py-3 px-2">方向</th>
                <th className="text-left py-3 px-2">类型</th>
                <th className="text-right py-3 px-2">数量</th>
                <th className="text-right py-3 px-2">价格</th>
                <th className="text-right py-3 px-2">手续费</th>
                <th className="text-right py-3 px-2">盈亏</th>
                <th className="text-right py-3 px-2">盈亏%</th>
                <th className="text-left py-3 px-2">来源</th>
                <th className="text-left py-3 px-4">状态</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((t) => (
                <tr key={t.id} className="border-b border-slate-800/50 hover:bg-slate-800/20">
                  <td className="py-2.5 px-4 text-slate-500">#{t.id}</td>
                  <td className="py-2.5 px-2 text-slate-300 whitespace-nowrap">
                    {t.executed_at ? new Date(t.executed_at).toLocaleString('zh-CN', {
                      month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
                    }) : '-'}
                  </td>
                  <td className="py-2.5 px-2 font-medium text-white">{t.symbol}</td>
                  <td className="py-2.5 px-2">
                    <span className={`px-1.5 py-0.5 rounded text-xs font-medium ${
                      t.action.includes('buy')
                        ? 'bg-emerald-500/10 text-emerald-400'
                        : 'bg-red-500/10 text-red-400'
                    }`}>
                      {t.action}
                    </span>
                  </td>
                  <td className="py-2.5 px-2 text-slate-400">{t.instrument_type}</td>
                  <td className="py-2.5 px-2 text-right text-slate-300">{t.quantity}</td>
                  <td className="py-2.5 px-2 text-right text-slate-300">${t.price?.toFixed(2)}</td>
                  <td className="py-2.5 px-2 text-right text-slate-400">${t.commission?.toFixed(2)}</td>
                  <td className={`py-2.5 px-2 text-right font-medium ${
                    t.realized_pnl > 0 ? 'text-emerald-400' :
                    t.realized_pnl < 0 ? 'text-red-400' : 'text-slate-400'
                  }`}>
                    {t.realized_pnl !== 0 ? `$${t.realized_pnl.toFixed(2)}` : '-'}
                  </td>
                  <td className={`py-2.5 px-2 text-right ${
                    t.pnl_percentage > 0 ? 'text-emerald-400' :
                    t.pnl_percentage < 0 ? 'text-red-400' : 'text-slate-400'
                  }`}>
                    {t.pnl_percentage !== 0 ? `${t.pnl_percentage.toFixed(2)}%` : '-'}
                  </td>
                  <td className="py-2.5 px-2 text-slate-500 text-xs">{t.signal_source}</td>
                  <td className="py-2.5 px-4">
                    <span className={`px-1.5 py-0.5 rounded text-xs ${
                      t.status === 'executed' ? 'bg-emerald-500/10 text-emerald-400' :
                      t.status === 'pending' ? 'bg-amber-500/10 text-amber-400' :
                      'bg-slate-500/10 text-slate-400'
                    }`}>{t.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {trades.length === 0 && !loading && (
            <div className="py-12 text-center text-slate-500">
              暂无交易记录
            </div>
          )}
          {loading && (
            <div className="py-12 flex justify-center">
              <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-cyan-400"></div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
