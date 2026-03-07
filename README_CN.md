<div align="center">

# 🏦 Super Hedge Fund Skill

<img src="banner.png" alt="Super Hedge Fund Skill Banner" width="100%">

**Claude Code 多代理 AI 股票分析技能**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Claude Code](https://img.shields.io/badge/Claude_Code-Skill-blue.svg)](https://claude.ai/code)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-green.svg)](https://www.python.org/)

[功能特性](#-功能特性) • [安装方法](#-安装方法) • [使用示例](#-使用示例) • [分析代理](#-分析代理) • [工作原理](#-工作原理)

</div>

---

## 📖 项目简介

**Super Hedge Fund Skill** 是一个 Claude Code 技能，将 Claude 转化为多代理对冲基金分析师。它结合了**规则驱动的精确计算**和**Claude 驱动的判断力**，提供全面的股票分析。

```
用户: "分析 AAPL, MSFT, NVDA"

→ 8个 AI 代理并行分析
→ 风险调整的仓位建议
→ 专业的 Markdown 分析报告
```

> ⚠️ **免责声明**: 仅供教育和研究目的，不构成投资建议。

---

## ✨ 功能特性

| 功能 | 描述 |
|---------|-------------|
| 🤖 **8个分析代理** | 基本面、技术面、估值、情绪 + 4个投资者人格 |
| 📊 **规则驱动精度** | 财务指标的确定性计算 |
| 🧠 **Claude 驱动洞察** | 模拟著名投资者的分析视角 |
| ⚖️ **风险管理** | 基于波动率的仓位限制 |
| 📝 **专业报告** | Markdown 格式的执行摘要 |
| 🔄 **多数据源** | Yahoo Finance 集成与缓存 |

---

## 🚀 安装方法

### 快速安装

```bash
# 克隆仓库
git clone https://github.com/StanleyChanH/super-hedge-fund-skill.git

# 复制到 Claude Code 技能目录
cp -r super-hedge-fund-skill/super-hedge-fund-skill ~/.claude/skills/
```

### 手动安装

```bash
# 创建技能目录（如果不存在）
mkdir -p ~/.claude/skills

# 下载并解压
curl -L https://github.com/StanleyChanH/super-hedge-fund-skill/archive/refs/heads/main.tar.gz | tar xz

# 复制技能文件夹
cp -r super-hedge-fund-skill-main/super-hedge-fund-skill ~/.claude/skills/
```

---

## 💡 使用示例

### 基础用法

```
用户: 分析一下 AAPL

Claude: [自动加载 Super Hedge Fund Skill]
    📊 获取 AAPL 数据...
    🤖 运行 8 个分析代理...
    ⚖️ 计算风险参数...
    📝 生成分析报告...
```

### 分析多只股票

```
用户: 帮我分析 AAPL, GOOGL, MSFT 这三只股票
```

### 简要模式

```
用户: 用简要模式分析 TSLA
```

---

## 🤖 分析代理

### 规则驱动代理

| 代理 | 功能 | 关键指标 |
|------|------|----------|
| 📊 **基本面分析** | 财务健康评估 | ROE, 净利率, 债务比, 增长率 |
| 📈 **技术分析** | 价格趋势分析 | EMA, RSI, MACD, 动量 |
| 💰 **估值分析** | 内在价值计算 | DCF, Owner Earnings, EV/EBITDA |
| 📰 **情绪分析** | 市场情绪判断 | 新闻情绪, 内部交易 |

### Claude 驱动投资者人格

| 投资者 | 风格 | 核心理念 |
|--------|------|----------|
| 🧠 **Warren Buffett** | 价值投资 | 护城河、ROE、内在价值、安全边际 |
| 🚀 **Cathie Wood** | 成长投资 | 颠覆性技术、AI/区块链、长期增长 |
| 📉 **Michael Burry** | 逆向投资 | 深度价值、与共识对赌、泡沫检测 |
| 📊 **Peter Lynch** | GARP 策略 | PEG < 1、可理解业务、复利潜力 |

---

## 🔧 工作原理

### 分析流程

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  输入解析   │ -> │  数据获取   │ -> │  代理分析   │
│ 股票代码    │    │ 价格/财务   │    │ 规则+Claude │
└─────────────┘    └─────────────┘    └─────────────┘
                                              │
                                              ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  报告输出   │ <- │  综合决策   │ <- │  风险评估   │
│ Markdown    │    │ 交易建议    │    │ 波动率/仓位 │
└─────────────┘    └─────────────┘    └─────────────┘
```

### 信号聚合

```python
# 统计信号
bullish_count = 看涨信号数
bearish_count = 看跌信号数
neutral_count = 中性信号数

# 确定共识
if bullish_count > bearish_count + 2:
    consensus = "bullish"
elif bearish_count > bullish_count + 2:
    consensus = "bearish"
else:
    consensus = "neutral"
```

---

## 📂 项目结构

```
super-hedge-fund-skill/
├── README.md                      # 英文文档
├── README_CN.md                   # 中文文档
└── super-hedge-fund-skill/        # 技能目录
    ├── SKILL.md                   # 主文件 (479 words)
    ├── scripts/                   # 可执行脚本
    │   ├── analysts.py            # 规则分析师实现
    │   ├── data_fetcher.py        # 数据获取模块
    │   ├── investor_prompts.py    # 投资者代理 Prompts
    │   └── report_generator.py    # 报告生成器
    ├── references/                # 参考文档
    │   ├── investor-agents.md     # 投资者人格详情
    │   └── analysis-methods.md    # 分析方法参考
    └── assets/                    # 输出模板
        └── report-template.md     # 报告模板
```

---

## 🔧 配置说明

### 支持的股票

支持 Yahoo Finance 上所有美股：
- 大盘股：AAPL, MSFT, GOOGL, AMZN, NVDA, TSLA, META
- 中小盘股：大多数 NYSE/NASDAQ 上市股票
- ETF：SPY, QQQ, IWM 等

### 数据来源

| 数据类型 | 来源 | 说明 |
|-----------|--------|-------|
| 价格数据 | Yahoo Finance | OHLCV, 60+ 天 |
| 财务数据 | Yahoo Finance | ROE, P/E, 利润率, 债务 |
| 新闻数据 | Yahoo Finance | 最近新闻标题 |

---

## 🧪 测试

```bash
# 运行模块测试
cd super-hedge-fund-skill/super-hedge-fund-skill/scripts
python -m analysts
python -m data_fetcher
python -m report_generator
```

---

## 🤝 参与贡献

欢迎贡献代码！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

---

## 📜 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

## ⚠️ 免责声明

**重要提示**: 本软件**仅供教育和研究目的**。

- ❌ 不是理财建议
- ❌ 不是买卖证券的推荐
- ❌ 不保证未来收益

投资有重大风险。历史表现不代表未来结果。在做出投资决策前，请始终进行自己的研究并咨询合格的理财顾问。

---

## 🙏 致谢

- 灵感来源于 [AI Hedge Fund](https://github.com/virattt/ai-hedge-fund) 项目
- 为 [Claude Code](https://claude.ai/code) 构建
- 数据由 [Yahoo Finance](https://finance.yahoo.com/) 提供

---

<div align="center">

**[⬆ 返回顶部](#-super-hedge-fund-skill)**

由 [StanleyChanH](https://github.com/StanleyChanH) 用 ❤️ 构建

</div>
