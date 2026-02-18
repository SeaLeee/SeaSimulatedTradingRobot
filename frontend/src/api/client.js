import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Dashboard
export const getDashboardSummary = () => api.get('/dashboard/summary')
export const getEquityCurve = (robotId, days = 90) =>
  api.get('/dashboard/equity-curve', { params: { robot_id: robotId, days } })
export const getSystemStatus = () => api.get('/dashboard/system-status')

// Strategies
export const getStrategies = (params) => api.get('/strategies/', { params })
export const getStrategy = (id) => api.get(`/strategies/${id}`)
export const createStrategy = (data) => api.post('/strategies/', data)
export const updateStrategy = (id, data) => api.put(`/strategies/${id}`, data)
export const deleteStrategy = (id) => api.delete(`/strategies/${id}`)
export const getStrategyPerformance = (id) => api.get(`/strategies/${id}/performance`)

// Robots
export const getRobots = (params) => api.get('/robots/', { params })
export const getRobot = (id) => api.get(`/robots/${id}`)
export const createRobot = (data) => api.post('/robots/', data)
export const updateRobot = (id, data) => api.put(`/robots/${id}`, data)
export const deleteRobot = (id) => api.delete(`/robots/${id}`)
export const startRobot = (id) => api.post(`/robots/${id}/start`)
export const stopRobot = (id) => api.post(`/robots/${id}/stop`)
export const pauseRobot = (id) => api.post(`/robots/${id}/pause`)
export const getRobotPositions = (id) => api.get(`/robots/${id}/positions`)
export const getRobotPortfolio = (id) => api.get(`/robots/${id}/portfolio`)

// Trades
export const getTrades = (params) => api.get('/trades/', { params })
export const getTradeSummary = (days = 30) => api.get('/trades/summary', { params: { days } })
export const executeTrades = (data) => api.post('/trades/execute', data)
export const getDailyPnl = (robotId, days = 30) =>
  api.get('/trades/pnl-daily', { params: { robot_id: robotId, days } })
export const getTradesBySymbol = (days = 30) => api.get('/trades/by-symbol', { params: { days } })

// Market Data
export const getPrice = (symbol) => api.get(`/market/price/${symbol}`)
export const getHistory = (symbol, days = 30, interval = '1d') =>
  api.get(`/market/history/${symbol}`, { params: { days, interval } })

export default api
