import { useState, useEffect } from 'react'
import { Save, RefreshCw, Server, Database, Clock } from 'lucide-react'
import { getSystemStatus } from '../api/client'

export default function Settings() {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchStatus() {
      try {
        const res = await getSystemStatus()
        setStatus(res.data)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchStatus()
    const interval = setInterval(fetchStatus, 10000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">系统设置</h1>

      {/* System Status */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
        <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <Server className="w-5 h-5 text-cyan-400" />
          系统状态
        </h3>
        {loading ? (
          <div className="flex justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-cyan-400"></div>
          </div>
        ) : status ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">系统状态</p>
              <p className={`text-sm font-medium ${
                status.status === 'healthy' ? 'text-emerald-400' : 'text-amber-400'
              }`}>
                {status.status === 'healthy' ? '正常' : '异常'}
              </p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">活跃机器人</p>
              <p className="text-sm font-medium text-white">{status.active_robots}</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">运行中</p>
              <p className="text-sm font-medium text-emerald-400">{status.running_robots}</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">错误</p>
              <p className={`text-sm font-medium ${
                status.error_robots > 0 ? 'text-red-400' : 'text-slate-400'
              }`}>{status.error_robots}</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">今日交易</p>
              <p className="text-sm font-medium text-white">{status.today_trades}</p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <p className="text-xs text-slate-500">总权益</p>
              <p className="text-sm font-medium text-cyan-400">
                ${status.total_equity?.toLocaleString('en-US', { minimumFractionDigits: 2 })}
              </p>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3 col-span-2">
              <p className="text-xs text-slate-500">系统时间</p>
              <p className="text-sm font-medium text-white">
                {status.system_time ? new Date(status.system_time).toLocaleString('zh-CN') : '-'}
              </p>
            </div>
          </div>
        ) : (
          <p className="text-slate-500">无法获取系统状态</p>
        )}
      </div>

      {/* Scheduled Jobs */}
      {status?.scheduled_jobs && (
        <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-amber-400" />
            定时任务
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="text-left py-2 px-3">任务ID</th>
                  <th className="text-left py-2 px-3">名称</th>
                  <th className="text-left py-2 px-3">触发器</th>
                  <th className="text-left py-2 px-3">下次执行</th>
                </tr>
              </thead>
              <tbody>
                {status.scheduled_jobs.map((j, i) => (
                  <tr key={i} className="border-b border-slate-800/50">
                    <td className="py-2 px-3 text-slate-400 font-mono text-xs">{j.id}</td>
                    <td className="py-2 px-3 text-white">{j.name}</td>
                    <td className="py-2 px-3 text-slate-400 font-mono text-xs">{j.trigger}</td>
                    <td className="py-2 px-3 text-slate-300">
                      {j.next_run ? new Date(j.next_run).toLocaleString('zh-CN') : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* n8n Integration Info */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
        <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <Database className="w-5 h-5 text-purple-400" />
          n8n 集成接口
        </h3>
        <div className="space-y-3 text-sm">
          <div className="bg-slate-800/50 rounded-lg p-3">
            <p className="text-slate-400 mb-1">发送交易信号</p>
            <code className="text-cyan-400 text-xs">POST /api/v1/webhook/n8n/signals</code>
          </div>
          <div className="bg-slate-800/50 rounded-lg p-3">
            <p className="text-slate-400 mb-1">创建/更新策略</p>
            <code className="text-cyan-400 text-xs">POST /api/v1/webhook/n8n/strategy</code>
          </div>
          <div className="bg-slate-800/50 rounded-lg p-3">
            <p className="text-slate-400 mb-1">控制机器人</p>
            <code className="text-cyan-400 text-xs">POST /api/v1/webhook/n8n/control</code>
          </div>
          <div className="bg-slate-800/50 rounded-lg p-3">
            <p className="text-slate-400 mb-1">获取系统状态</p>
            <code className="text-cyan-400 text-xs">GET /api/v1/webhook/n8n/status</code>
          </div>
          <div className="mt-4 p-3 bg-amber-500/5 border border-amber-500/20 rounded-lg">
            <p className="text-amber-400 text-xs">
              在 n8n 中配置 HTTP Request 节点时，请添加 Header:<br />
              <code className="text-white">X-Webhook-Secret: your-n8n-webhook-secret</code>
            </p>
          </div>
        </div>
      </div>

      {/* API Documentation Link */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-5">
        <h3 className="text-lg font-semibold text-white mb-2">API 文档</h3>
        <p className="text-sm text-slate-400 mb-3">
          完整的 API 文档可通过 Swagger UI 访问
        </p>
        <a
          href="/api/docs"
          target="_blank"
          className="inline-block px-4 py-2 bg-cyan-600 text-white rounded-lg text-sm hover:bg-cyan-500"
        >
          打开 API 文档
        </a>
      </div>
    </div>
  )
}
