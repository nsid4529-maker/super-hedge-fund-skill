# Analysis Methods Reference

## Fundamental Analysis (Rule-Based)

**Metrics & Scoring**:

| Metric | Bullish | Neutral | Bearish | Weight |
|--------|---------|---------|---------|--------|
| ROE | > 20% | 10-20% | < 10% | 20% |
| Net Margin | > 20% | 10-20% | < 10% | 15% |
| Debt/Equity | < 0.3 | 0.3-0.6 | > 0.6 | 15% |
| Current Ratio | > 2.0 | 1.0-2.0 | < 1.0 | 10% |
| Revenue Growth | > 15% | 5-15% | < 5% | 20% |
| P/E Ratio | < 15 | 15-25 | > 25 | 20% |

**Signal Generation**:
```python
score = sum(metric_scores * weights)
if score >= 60: signal = "bullish"
elif score <= 40: signal = "bearish"
else: signal = "neutral"
confidence = min(score, 100)
```

---

## Technical Analysis (Rule-Based)

**Indicators**:

| Indicator | Calculation | Signal |
|-----------|-------------|--------|
| EMA Trend | EMA8 > EMA21 > EMA55 | Bullish trend |
| RSI (14) | < 30 / > 70 | Oversold/Overbought |
| MACD | Signal cross | Trend change |
| Bollinger | Price position | Mean reversion |
| ADX | > 25 | Strong trend |

**Weights**:
- Trend Following: 25%
- Mean Reversion: 20%
- Momentum: 25%
- Volatility: 15%
- Statistical Arbitrage: 15%

**Signal Aggregation**:
```python
signal_score = (
    trend_signal * 0.25 +
    mean_reversion_signal * 0.20 +
    momentum_signal * 0.25 +
    volatility_signal * 0.15 +
    stat_arb_signal * 0.15
)

if signal_score > 0.3: signal = "bullish"
elif signal_score < -0.3: signal = "bearish"
else: signal = "neutral"
```

---

## Valuation Analysis (Rule-Based)

**Methods & Weights**:

| Method | Weight | Description |
|--------|--------|-------------|
| DCF | 35% | 3-stage discounted cash flow |
| Owner Earnings | 35% | Buffett method |
| EV/EBITDA | 20% | Relative valuation |
| Residual Income | 10% | Edwards-Bell-Ohlson model |

**DCF Valuation**:
```python
# 3-stage DCF
# Stage 1: High growth (years 1-5)
# Stage 2: Transition (years 6-10)
# Stage 3: Terminal value

pv_fcf = sum(fcf_year_n / (1 + wacc) ** n for n in 1..10)
terminal_value = fcf_year_10 * (1 + g) / (wacc - g)
intrinsic_value = pv_fcf + terminal_value / (1 + wacc) ** 10
```

**Owner Earnings (Buffett)**:
```python
owner_earnings = net_income + depreciation - capex - working_capital_change
intrinsic_value = owner_earnings / (discount_rate - growth_rate)
# Apply 25% margin of safety
```

**Signal Rules**:
```python
gap = (intrinsic_value - market_cap) / market_cap

if gap > 0.15: signal = "bullish"    # 15%+ undervalued
elif gap < -0.15: signal = "bearish" # 15%+ overvalued
else: signal = "neutral"
```

---

## Risk Management

**Volatility Classification**:

| Level | Annual Vol | Max Position |
|-------|------------|--------------|
| Low | < 15% | 25% |
| Medium | 15-30% | 20% |
| High | 30-50% | 15% |
| Very High | > 50% | 10% |

**Position Sizing**:
```python
max_position = portfolio_value * base_limit * correlation_adjustment
```

**Correlation Adjustment**:
- High correlation (≥0.8): 0.7x
- Medium-high (0.6-0.8): 0.85x
- Medium (0.4-0.6): 1.0x
- Low (0.2-0.4): 1.05x
- Very low (<0.2): 1.10x
