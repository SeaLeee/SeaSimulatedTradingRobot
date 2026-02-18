# Sea Simulated Trading Robot 🌊🤖

模拟交易机器人系统 - 支持多策略、多机器人类型的模拟交易平台

## 系统架构

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   n8n / 外部  │────▶│  FastAPI API  │────▶│   机器人引擎  │
│   系统调用    │     │   REST API    │     │   (6种类型)   │
└──────────────┘     └──────┬───────┘     └──────┬───────┘
                           │                     │
                    ┌──────▼───────┐     ┌──────▼───────┐
                    │  SQLite/DB   │     │  市场数据服务  │
                    │  (交易/策略)  │     │  (yfinance等) │
                    └──────────────┘     └──────────────┘
                           │
                    ┌──────▼───────┐
                    │  React 前端   │
                    │  (Dashboard)  │
                    └──────────────┘
```

## 功能特性

### 机器人类型
| 类型 | 说明 |
|------|------|
| **正股机器人** (StockRobot) | 执行正股买卖策略 |
| **期权机器人** (OptionsRobot) | 执行期权策略 (Call/Put), 支持 Greeks |
| **混合策略机器人** (MixedRobot) | 按权重分配资金执行多个策略 |
| **高胜率机器人** (WinRateRobot) | 自动筛选高胜率策略执行 |
| **自更新机器人** (SelfUpdatingRobot) | 基于绩效/LLM/贝叶斯优化自动更新策略参数 |
| **日内交易机器人** (IntradayRobot) | 高频日内交易，收盘自动平仓 |

### 核心功能
- ✅ **策略管理**: 创建、编辑、归档策略，支持 JSON 参数配置
- ✅ **交易执行**: 模拟市价/限价/止损单执行，含手续费和滑点模拟
- ✅ **持仓管理**: 实时跟踪持仓、计算未实现盈亏
- ✅ **组合管理**: 资金追踪、最大回撤、总收益率
- ✅ **定时调度**: APScheduler 驱动，市场时间自动运行
- ✅ **n8n 集成**: Webhook 接口，支持信号接收/策略配置/机器人控制
- ✅ **监控告警**: 实时状态监控、绩效追踪
- ✅ **UI 仪表盘**: React + Tailwind 实现，图表展示收益曲线
- ✅ **日志系统**: Loguru 驱动，交易日志独立记录

### 自更新策略系统
SelfUpdatingRobot 支持三种自动优化方法：
1. **绩效反馈优化** - 基于近期交易统计自动调整风险参数
2. **LLM 优化** - 调用 GPT-4 分析绩效并建议参数调整
3. **贝叶斯优化** - 使用 scipy 的 L-BFGS-B 算法寻找最优参数

## 快速开始

### 环境要求
- Python 3.11+
- Node.js 18+
- (可选) Docker

### 后端启动

```bash
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env  # 编辑配置
python run.py
```

API 文档: http://localhost:8000/api/docs

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问: http://localhost:3000

### Docker 启动

```bash
docker-compose up -d
```

## API 接口

### 策略管理
```
GET    /api/v1/strategies/           # 列出策略
POST   /api/v1/strategies/           # 创建策略
PUT    /api/v1/strategies/{id}       # 更新策略
DELETE /api/v1/strategies/{id}       # 归档策略
```

### 机器人管理
```
GET    /api/v1/robots/               # 列出机器人
POST   /api/v1/robots/               # 创建机器人
POST   /api/v1/robots/{id}/start     # 启动
POST   /api/v1/robots/{id}/stop      # 停止
POST   /api/v1/robots/{id}/pause     # 暂停
```

### 交易
```
GET    /api/v1/trades/               # 交易历史
POST   /api/v1/trades/execute        # 执行信号
GET    /api/v1/trades/pnl-daily      # 每日盈亏
GET    /api/v1/trades/summary        # 交易统计
```

### n8n 集成
```
POST   /api/v1/webhook/n8n/signals   # 接收交易信号
POST   /api/v1/webhook/n8n/strategy  # 创建/更新策略
POST   /api/v1/webhook/n8n/control   # 控制机器人
GET    /api/v1/webhook/n8n/status    # 系统状态
```

## n8n 信号格式

```json
{
  "robot_id": 1,
  "signals": [
    {
      "symbol": "AAPL",
      "action": "buy",
      "instrument_type": "stock",
      "quantity": 100,
      "order_type": "market",
      "stop_loss": 145.0,
      "take_profit": 165.0
    },
    {
      "symbol": "TSLA",
      "action": "buy_to_open",
      "instrument_type": "call",
      "quantity": 10,
      "order_type": "limit",
      "limit_price": 5.50,
      "strike_price": 250.0,
      "expiry_date": "2026-03-20",
      "stop_loss": 3.0,
      "take_profit": 10.0
    }
  ]
}
```

## 数据源

系统支持多数据源，优先级自动降级：

| 数据源 | 费用 | 实时性 | 推荐场景 |
|--------|------|--------|----------|
| **yfinance** (默认) | 免费 | 延迟15min | 模拟交易、学习 |
| **EODHD** | $20/月起 | 实时可选 | 历史数据分析 |
| **Polygon.io** | $29/月起 | 实时 | 生产级实时交易 |
| **Alpha Vantage** | 免费/付费 | 延迟 | 基础数据需求 |

**推荐**: 模拟交易使用 yfinance (免费)；如需实时数据，推荐 **Polygon.io** (美股最佳实时源)

## 项目结构

```
SeaSimulatedTradingRobot/
├── backend/
│   ├── app/
│   │   ├── api/          # REST API 路由
│   │   │   ├── dashboard.py    # 仪表盘数据
│   │   │   ├── robots.py       # 机器人 CRUD + 控制
│   │   │   ├── strategies.py   # 策略 CRUD
│   │   │   ├── trades.py       # 交易查询/执行
│   │   │   ├── market_data.py  # 市场数据查询
│   │   │   └── webhook.py      # n8n Webhook
│   │   ├── core/         # 机器人引擎
│   │   │   ├── robot_base.py        # 基类
│   │   │   ├── stock_robot.py       # 正股机器人
│   │   │   ├── options_robot.py     # 期权机器人
│   │   │   ├── mixed_robot.py       # 混合策略
│   │   │   ├── winrate_robot.py     # 高胜率选择
│   │   │   ├── self_updating_robot.py  # 自更新
│   │   │   ├── intraday_robot.py    # 日内交易
│   │   │   └── robot_factory.py     # 工厂模式
│   │   ├── models/       # SQLAlchemy 数据模型
│   │   ├── schemas/      # Pydantic 校验模型
│   │   ├── services/     # 业务服务
│   │   │   ├── market_data.py       # 市场数据(多源)
│   │   │   ├── scheduler_service.py # 定时调度
│   │   │   └── monitoring.py        # 监控服务
│   │   ├── utils/        # 工具类
│   │   ├── config.py     # 配置
│   │   ├── database.py   # 数据库
│   │   └── main.py       # FastAPI 入口
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/          # API 客户端
│   │   ├── components/   # React 组件
│   │   │   ├── Layout.jsx
│   │   │   └── charts/   # 图表组件
│   │   ├── pages/        # 页面组件
│   │   │   ├── Dashboard.jsx   # 仪表盘
│   │   │   ├── Strategies.jsx  # 策略管理
│   │   │   ├── Robots.jsx      # 机器人管理
│   │   │   ├── Trades.jsx      # 交易记录
│   │   │   └── Settings.jsx    # 系统设置
│   │   └── App.jsx
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## License

MIT
