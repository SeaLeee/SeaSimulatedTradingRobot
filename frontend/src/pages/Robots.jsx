import { useState, useEffect } from 'react'
import {
  Plus, Play, Square, Pause, Trash2, RefreshCw, Bot,
  Settings as SettingsIcon
} from 'lucide-react'
import {
  getRobots, createRobot, startRobot, stopRobot, pauseRobot, deleteRobot,
  getStrategies
} from '../api/client'

const ROBOT_TYPES = [
  { value: 'stock', label: '正股机器人', desc: '执行正股交易策略' },
  { value: 'options', label: '期权机器人', desc: '执行期权交易策略' },
  { value: 'mixed', label: '混合策略机器人', desc: '按权重执行多策略' },
  { value: 'winrate', label: '高胜率机器人', desc: '自动选择高胜率策略' },
  { value: 'self_updating', label: '自更新机器人', desc: 'AI自动优化策略参数' },
  { value: 'intraday', label: '日内交易机器人', desc: '高频日内交易' },
]

const STATE_MAP = {
  idle: { label: '空闲', color: 'bg-slate-400' },
  running: { label: '运行中', color: 'bg-emerald-400' },
  paused: { label: '已暂停', color: 'bg-amber-400' },
  error: { label: '错误', color: 'bg-red-400' },
  stopped: { label: '已停止', color: 'bg-slate-500' },
}

function RobotModal({ onSave, onClose, strategies }) {
  const [form, setForm] = useState({
    name: '', type: 'stock', strategy_id: null,
    initial_capital: 100000, max_daily_trades: 50,
    max_position_value: 50000, is_intraday: false,
    intraday_interval_seconds: 60, auto_update_enabled: false,
    min_win_rate: 0.5, top_n_strategies: 3,
  })

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-slate-900 rounded-xl border border-slate-700 p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <h3 className="text-lg font-bold text-white mb-4">新建机器人</h3>
        <form
          onSubmit={(e) => { e.preventDefault(); onSave(form); onClose() }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm text-slate-400 mb-1">机器人名称</label>
            <input
              type="text" required value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
            />
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">类型</label>
            <div className="grid grid-cols-2 gap-2">
              {ROBOT_TYPES.map((t) => (
                <button
                  type="button" key={t.value}
                  onClick={() => setForm({ ...form, type: t.value, is_intraday: t.value === 'intraday' })}
                  className={`text-left p-3 rounded-lg border text-sm transition-colors ${
                    form.type === t.value
                      ? 'border-cyan-500 bg-cyan-500/10 text-cyan-400'
                      : 'border-slate-700 text-slate-400 hover:border-slate-600'
                  }`}
                >
                  <span className="font-medium">{t.label}</span>
                  <p className="text-xs mt-0.5 opacity-60">{t.desc}</p>
                </button>
              ))}
            </div>
          </div>

          {form.type !== 'winrate' && (
            <div>
              <label className="block text-sm text-slate-400 mb-1">关联策略</label>
              <select
                value={form.strategy_id || ''}
                onChange={(e) => setForm({ ...form, strategy_id: e.target.value ? +e.target.value : null })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              >
                <option value="">-- 选择策略 --</option>
                {strategies.map((s) => (
                  <option key={s.id} value={s.id}>{s.name} ({s.type})</option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-slate-400 mb-1">初始资金</label>
              <input
                type="number" step="10000" value={form.initial_capital}
                onChange={(e) => setForm({ ...form, initial_capital: +e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-400 mb-1">日交易上限</label>
              <input
                type="number" value={form.max_daily_trades}
                onChange={(e) => setForm({ ...form, max_daily_trades: +e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
          </div>

          {form.type === 'intraday' && (
            <div>
              <label className="block text-sm text-slate-400 mb-1">检查间隔 (秒)</label>
              <input
                type="number" value={form.intraday_interval_seconds}
                onChange={(e) => setForm({ ...form, intraday_interval_seconds: +e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
          )}

          {form.type === 'self_updating' && (
            <label className="flex items-center gap-2 text-sm text-slate-400">
              <input
                type="checkbox" checked={form.auto_update_enabled}
                onChange={(e) => setForm({ ...form, auto_update_enabled: e.target.checked })}
                className="rounded"
              />
              启用自动策略更新 (AI驱动)
            </label>
          )}

          {form.type === 'winrate' && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-slate-400 mb-1">最低胜率</label>
                <input
                  type="number" step="0.05" value={form.min_win_rate}
                  onChange={(e) => setForm({ ...form, min_win_rate: +e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                />
              </div>
              <div>
                <label className="block text-sm text-slate-400 mb-1">Top N 策略</label>
                <input
                  type="number" value={form.top_n_strategies}
                  onChange={(e) => setForm({ ...form, top_n_strategies: +e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
                />
              </div>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose}
              className="px-4 py-2 text-sm text-slate-400 hover:text-white">
              取消
            </button>
            <button type="submit"
              className="px-4 py-2 text-sm bg-cyan-600 text-white rounded-lg hover:bg-cyan-500">
              创建
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function Robots() {
  const [robots, setRobots] = useState([])
  const [strategies, setStrategies] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)

  const fetchData = async () => {
    try {
      const [robRes, stratRes] = await Promise.all([
        getRobots(),
        getStrategies(),
      ])
      setRobots(robRes.data)
      setStrategies(stratRes.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  const handleCreate = async (form) => {
    try {
      await createRobot(form)
      fetchData()
    } catch (err) {
      alert('创建失败: ' + (err.response?.data?.detail || err.message))
    }
  }

  const handleAction = async (id, action) => {
    try {
      if (action === 'start') await startRobot(id)
      else if (action === 'stop') await stopRobot(id)
      else if (action === 'pause') await pauseRobot(id)
      else if (action === 'delete') {
        if (!confirm('确定要停用此机器人吗？')) return
        await deleteRobot(id)
      }
      fetchData()
    } catch (err) {
      alert('操作失败: ' + (err.response?.data?.detail || err.message))
    }
  }

  const getTypeName = (type) => ROBOT_TYPES.find((t) => t.value === type)?.label || type

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">机器人管理</h1>
        <div className="flex gap-2">
          <button onClick={fetchData}
            className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800">
            <RefreshCw className="w-5 h-5" />
          </button>
          <button onClick={() => setShowModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-cyan-600 text-white rounded-lg hover:bg-cyan-500 text-sm">
            <Plus className="w-4 h-4" /> 新建机器人
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-cyan-400"></div>
        </div>
      ) : robots.length === 0 ? (
        <div className="text-center py-20 text-slate-500">
          <Bot className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p>暂无机器人，点击"新建机器人"开始</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {robots.map((r) => {
            const st = STATE_MAP[r.state] || STATE_MAP.idle
            return (
              <div key={r.id} className="bg-slate-900 rounded-xl border border-slate-800 p-5 hover:border-slate-700 transition-colors">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-slate-800 rounded-lg">
                      <Bot className="w-6 h-6 text-cyan-400" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-white">{r.name}</h3>
                      <p className="text-xs text-slate-400">{getTypeName(r.type)}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className={`w-2 h-2 rounded-full ${st.color} ${
                      r.state === 'running' ? 'animate-pulse' : ''
                    }`}></span>
                    <span className="text-xs text-slate-400">{st.label}</span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 mt-4 text-xs">
                  <div className="bg-slate-800/50 rounded p-2">
                    <span className="text-slate-500">资金</span>
                    <p className="text-slate-300 font-medium">
                      ${r.current_capital?.toLocaleString('en-US', { minimumFractionDigits: 0 })}
                    </p>
                  </div>
                  <div className="bg-slate-800/50 rounded p-2">
                    <span className="text-slate-500">回报</span>
                    <p className={`font-medium ${
                      r.current_capital >= r.initial_capital ? 'text-emerald-400' : 'text-red-400'
                    }`}>
                      {r.initial_capital > 0
                        ? ((r.current_capital - r.initial_capital) / r.initial_capital * 100).toFixed(2) + '%'
                        : '0%'}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-1 mt-4 pt-3 border-t border-slate-800">
                  {r.state !== 'running' && (
                    <button onClick={() => handleAction(r.id, 'start')}
                      className="flex items-center gap-1 px-2.5 py-1.5 text-xs text-emerald-400 hover:bg-emerald-500/10 rounded">
                      <Play className="w-3.5 h-3.5" /> 启动
                    </button>
                  )}
                  {r.state === 'running' && (
                    <>
                      <button onClick={() => handleAction(r.id, 'pause')}
                        className="flex items-center gap-1 px-2.5 py-1.5 text-xs text-amber-400 hover:bg-amber-500/10 rounded">
                        <Pause className="w-3.5 h-3.5" /> 暂停
                      </button>
                      <button onClick={() => handleAction(r.id, 'stop')}
                        className="flex items-center gap-1 px-2.5 py-1.5 text-xs text-red-400 hover:bg-red-500/10 rounded">
                        <Square className="w-3.5 h-3.5" /> 停止
                      </button>
                    </>
                  )}
                  <div className="flex-1" />
                  <button onClick={() => handleAction(r.id, 'delete')}
                    className="p-1.5 text-slate-500 hover:text-red-400 rounded">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {showModal && (
        <RobotModal
          onSave={handleCreate}
          onClose={() => setShowModal(false)}
          strategies={strategies}
        />
      )}
    </div>
  )
}
