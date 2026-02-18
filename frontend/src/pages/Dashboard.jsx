import { useState, useEffect } from 'react'
import {
  TrendingUp, TrendingDown, Bot, DollarSign, Activity,
  BarChart3, Target, Zap
} from 'lucide-react'
import { getDashboardSummary, getDailyPnl, getTradesBySymbol } from '../api/client'
import PnLChart from '../components/charts/PnLChart'
import PortfolioChart from '../components/charts/PortfolioChart'

function StatCard({ title, value, subtitle, icon: Icon, trend, color = 'cyan' }) {
  const colorMap = {
    cyan: 'bg-cyan-500/10 text-cyan-400',
    green: 'bg-emerald-500/10 text-emerald-400',
    red: 'bg-red-500/10 text-red-400',
    amber: 'bg-amber-500/10 text-amber-400',
    purple: 'bg-purple-500/10 text-purple-400',
  }

  return (
    <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-400">{title}</p>
          <p className="text-2xl font-bold text-white mt-1">{value}</p>
          {subtitle && (
            <p className={`text-sm mt-1 ${
              trend === 'up' ? 'text-emerald-400' : trend === 'down' ? 'text-red-400' : 'text-slate-400'
            }`}>
              {trend === 'up' && <TrendingUp className="w-3 h-3 inline mr-1" />}
              {trend === 'down' && <TrendingDown className="w-3 h-3 inline mr-1" />}
              {subtitle}
            </p>
          )}
        </div>
        <div className={`p-3 rounded-lg ${colorMap[color]}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [dailyPnl, setDailyPnl] = useState([])
  const [symbolData, setSymbolData] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchData() {
      try {
        const [sumRes, pnlRes, symRes] = await Promise.all([
          getDashboardSummary().catch(() => ({ data: null })),
          getDailyPnl(null, 30).catch(() => ({ data: [] })),
          getTradesBySymbol(30).catch(() => ({ data: [] })),
        ])
        setSummary(sumRes.data)
        setDailyPnl(pnlRes.data || [])
        setSymbolData(symRes.data || [])
      } catch (err) {
        console.error('Dashboard fetch error:', err)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
    const interval = setInterval(fetchData, 30000) // Refresh every 30s
    return () => clearInterval(interval)
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-cyan-400"></div>
      </div>
    )
  }

  const s = summary || {}

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">仪表盘</h1>
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></div>
          实时更新
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="总权益"
          value={`$${(s.total_equity || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`}
          subtitle={`${(s.total_return_pct || 0).toFixed(2)}% 总收益`}
          trend={s.total_return_pct >= 0 ? 'up' : 'down'}
          icon={DollarSign}
          color="cyan"
        />
        <StatCard
          title="今日盈亏"
          value={`$${(s.today_pnl || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`}
          subtitle={`${s.today_trades || 0} 笔交易`}
          trend={s.today_pnl >= 0 ? 'up' : 'down'}
          icon={Activity}
          color={s.today_pnl >= 0 ? 'green' : 'red'}
        />
        <StatCard
          title="活跃机器人"
          value={`${s.active_robots || 0} / ${s.total_robots || 0}`}
          subtitle={`${s.total_strategies || 0} 个策略`}
          icon={Bot}
          color="purple"
        />
        <StatCard
          title="总胜率"
          value={`${((s.overall_win_rate || 0) * 100).toFixed(1)}%`}
          subtitle={`${s.winning_trades || 0}W / ${s.losing_trades || 0}L`}
          trend={s.overall_win_rate >= 0.5 ? 'up' : 'down'}
          icon={Target}
          color="amber"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" />
            累计盈亏曲线
          </h3>
          <PnLChart data={dailyPnl} />
        </div>

        <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Zap className="w-5 h-5 text-amber-400" />
            品种盈亏分布
          </h3>
          <PortfolioChart data={symbolData} />
        </div>
      </div>

      {/* Recent Trades */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
        <h3 className="text-lg font-semibold text-white mb-4">最近交易</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="text-left py-3 px-2">时间</th>
                <th className="text-left py-3 px-2">品种</th>
                <th className="text-left py-3 px-2">方向</th>
                <th className="text-left py-3 px-2">类型</th>
                <th className="text-right py-3 px-2">数量</th>
                <th className="text-right py-3 px-2">价格</th>
                <th className="text-right py-3 px-2">盈亏</th>
                <th className="text-left py-3 px-2">状态</th>
              </tr>
            </thead>
            <tbody>
              {(s.recent_trades || []).map((trade) => (
                <tr key={trade.id} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                  <td className="py-3 px-2 text-slate-300">
                    {trade.executed_at ? new Date(trade.executed_at).toLocaleString('zh-CN') : '-'}
                  </td>
                  <td className="py-3 px-2 font-medium text-white">{trade.symbol}</td>
                  <td className="py-3 px-2">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                      trade.action.includes('buy')
                        ? 'bg-emerald-500/10 text-emerald-400'
                        : 'bg-red-500/10 text-red-400'
                    }`}>
                      {trade.action === 'buy' ? '买入' : trade.action === 'sell' ? '卖出' :
                       trade.action === 'buy_to_open' ? '买开' : trade.action === 'sell_to_close' ? '卖平' :
                       trade.action}
                    </span>
                  </td>
                  <td className="py-3 px-2 text-slate-300">
                    {trade.instrument_type === 'stock' ? '正股' :
                     trade.instrument_type === 'call' ? 'Call' : 'Put'}
                  </td>
                  <td className="py-3 px-2 text-right text-slate-300">{trade.quantity}</td>
                  <td className="py-3 px-2 text-right text-slate-300">
                    ${trade.price?.toFixed(2)}
                  </td>
                  <td className={`py-3 px-2 text-right font-medium ${
                    trade.realized_pnl > 0 ? 'text-emerald-400' :
                    trade.realized_pnl < 0 ? 'text-red-400' : 'text-slate-400'
                  }`}>
                    {trade.realized_pnl !== 0 ? `$${trade.realized_pnl.toFixed(2)}` : '-'}
                  </td>
                  <td className="py-3 px-2">
                    <span className={`px-2 py-0.5 rounded text-xs ${
                      trade.status === 'executed' ? 'bg-emerald-500/10 text-emerald-400' :
                      trade.status === 'pending' ? 'bg-amber-500/10 text-amber-400' :
                      'bg-slate-500/10 text-slate-400'
                    }`}>
                      {trade.status === 'executed' ? '已执行' :
                       trade.status === 'pending' ? '待执行' : trade.status}
                    </span>
                  </td>
                </tr>
              ))}
              {(!s.recent_trades || s.recent_trades.length === 0) && (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-slate-500">
                    暂无交易记录
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Top Strategies */}
      {s.top_performers && s.top_performers.length > 0 && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
          <h3 className="text-lg font-semibold text-white mb-4">Top 策略表现</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {s.top_performers.map((strat, i) => (
              <div key={i} className="bg-slate-800/50 rounded-lg p-4">
                <p className="text-sm text-slate-400 truncate">{strat.name}</p>
                <p className={`text-xl font-bold mt-1 ${
                  strat.pnl >= 0 ? 'text-emerald-400' : 'text-red-400'
                }`}>
                  ${strat.pnl.toFixed(2)}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  胜率 {(strat.win_rate * 100).toFixed(1)}%
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
