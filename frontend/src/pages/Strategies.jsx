import { useState, useEffect } from 'react'
import { Plus, Edit2, Trash2, TrendingUp, RefreshCw } from 'lucide-react'
import { getStrategies, createStrategy, updateStrategy, deleteStrategy } from '../api/client'

const STRATEGY_TYPES = [
  { value: 'stock', label: '正股策略' },
  { value: 'options', label: '期权策略' },
  { value: 'mixed', label: '混合策略' },
]

function StrategyModal({ strategy, onSave, onClose }) {
  const [form, setForm] = useState(
    strategy || {
      name: '', type: 'stock', description: '', parameters: {},
      max_position_size: 10000, risk_per_trade: 0.02,
      stop_loss_pct: 0.05, take_profit_pct: 0.1,
    }
  )

  const handleSubmit = async (e) => {
    e.preventDefault()
    await onSave(form)
    onClose()
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-slate-900 rounded-xl border border-slate-700 p-6 w-full max-w-lg">
        <h3 className="text-lg font-bold text-white mb-4">
          {strategy ? '编辑策略' : '新建策略'}
        </h3>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-slate-400 mb-1">策略名称</label>
            <input
              type="text" required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            />
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">策略类型</label>
            <select
              value={form.type}
              onChange={(e) => setForm({ ...form, type: e.target.value })}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            >
              {STRATEGY_TYPES.map((t) => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">描述</label>
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
              rows="2"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-slate-400 mb-1">最大持仓</label>
              <input
                type="number" step="1000"
                value={form.max_position_size}
                onChange={(e) => setForm({ ...form, max_position_size: +e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-400 mb-1">单笔风险比</label>
              <input
                type="number" step="0.005"
                value={form.risk_per_trade}
                onChange={(e) => setForm({ ...form, risk_per_trade: +e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-400 mb-1">止损 %</label>
              <input
                type="number" step="0.01"
                value={form.stop_loss_pct || ''}
                onChange={(e) => setForm({ ...form, stop_loss_pct: +e.target.value || null })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-400 mb-1">止盈 %</label>
              <input
                type="number" step="0.01"
                value={form.take_profit_pct || ''}
                onChange={(e) => setForm({ ...form, take_profit_pct: +e.target.value || null })}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1">参数 (JSON)</label>
            <textarea
              value={typeof form.parameters === 'string' ? form.parameters : JSON.stringify(form.parameters, null, 2)}
              onChange={(e) => {
                try { setForm({ ...form, parameters: JSON.parse(e.target.value) }) }
                catch { setForm({ ...form, parameters: e.target.value }) }
              }}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm font-mono"
              rows="3"
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose}
              className="px-4 py-2 text-sm text-slate-400 hover:text-white">
              取消
            </button>
            <button type="submit"
              className="px-4 py-2 text-sm bg-cyan-600 text-white rounded-lg hover:bg-cyan-500">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function Strategies() {
  const [strategies, setStrategies] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)
  const [editing, setEditing] = useState(null)

  const fetchStrategies = async () => {
    try {
      const res = await getStrategies()
      setStrategies(res.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchStrategies() }, [])

  const handleSave = async (form) => {
    try {
      if (editing) {
        await updateStrategy(editing.id, form)
      } else {
        await createStrategy(form)
      }
      fetchStrategies()
      setEditing(null)
    } catch (err) {
      alert('保存失败: ' + (err.response?.data?.detail || err.message))
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('确定要归档此策略吗？')) return
    try {
      await deleteStrategy(id)
      fetchStrategies()
    } catch (err) {
      alert('删除失败')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">策略管理</h1>
        <div className="flex gap-2">
          <button onClick={fetchStrategies}
            className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800">
            <RefreshCw className="w-5 h-5" />
          </button>
          <button onClick={() => { setEditing(null); setShowModal(true) }}
            className="flex items-center gap-2 px-4 py-2 bg-cyan-600 text-white rounded-lg hover:bg-cyan-500 text-sm">
            <Plus className="w-4 h-4" /> 新建策略
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-cyan-400"></div>
        </div>
      ) : strategies.length === 0 ? (
        <div className="text-center py-20 text-slate-500">
          <TrendingUp className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p>暂无策略，点击"新建策略"开始</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {strategies.map((s) => (
            <div key={s.id} className="bg-slate-900 rounded-xl border border-slate-800 p-5 hover:border-slate-700 transition-colors">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold text-white">{s.name}</h3>
                  <p className="text-xs text-slate-400 mt-1">{s.description || '无描述'}</p>
                </div>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                  s.type === 'stock' ? 'bg-cyan-500/10 text-cyan-400' :
                  s.type === 'options' ? 'bg-purple-500/10 text-purple-400' :
                  'bg-amber-500/10 text-amber-400'
                }`}>
                  {s.type === 'stock' ? '正股' : s.type === 'options' ? '期权' : '混合'}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2 mt-4 text-xs">
                <div className="bg-slate-800/50 rounded p-2">
                  <span className="text-slate-500">最大持仓</span>
                  <p className="text-slate-300 font-medium">${s.max_position_size?.toLocaleString()}</p>
                </div>
                <div className="bg-slate-800/50 rounded p-2">
                  <span className="text-slate-500">风险比</span>
                  <p className="text-slate-300 font-medium">{(s.risk_per_trade * 100).toFixed(1)}%</p>
                </div>
              </div>

              <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-800">
                <div className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${
                    s.status === 'active' ? 'bg-emerald-400' :
                    s.status === 'inactive' ? 'bg-amber-400' : 'bg-slate-500'
                  }`}></span>
                  <span className="text-xs text-slate-400">
                    v{s.version} · {s.source}
                  </span>
                </div>
                <div className="flex gap-1">
                  <button onClick={() => { setEditing(s); setShowModal(true) }}
                    className="p-1.5 text-slate-400 hover:text-cyan-400 rounded">
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button onClick={() => handleDelete(s.id)}
                    className="p-1.5 text-slate-400 hover:text-red-400 rounded">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showModal && (
        <StrategyModal
          strategy={editing}
          onSave={handleSave}
          onClose={() => { setShowModal(false); setEditing(null) }}
        />
      )}
    </div>
  )
}
