"""
AI Hedge Fund - Analyst Agents Module
Rule-based analysis implementations
"""

import math
from typing import Dict, List, Optional, Tuple


# ============ Signal Icons ============

SIGNAL_ICONS = {
    "bullish": "🟢",
    "bearish": "🔴",
    "neutral": "🟡"
}


# ============ Fundamental Analyst ============

def analyze_fundamentals(financials: dict) -> dict:
    """
    Fundamental analysis (rule-based)
    
    Dimensions:
    - Profitability: ROE, Net Margin, Operating Margin
    - Growth: Revenue Growth, Earnings Growth
    - Financial Health: Debt/Equity, Current Ratio
    - Valuation: P/E, P/B
    
    Returns:
        {
            "signal": "bullish/bearish/neutral",
            "confidence": 0-100,
            "reasoning": "...",
            "details": {...}
        }
    """
    score = 0
    details = {}
    reasons = []

    # Profitability Analysis
    roe = financials.get("roe")
    if roe is not None:
        roe_pct = roe * 100 if roe < 1 else roe
        if roe_pct > 15:
            score += 20
            details["roe"] = {"value": roe_pct, "status": "excellent"}
            reasons.append(f"ROE {roe_pct:.1f}%")
        elif roe_pct > 10:
            score += 10
            details["roe"] = {"value": roe_pct, "status": "good"}
        else:
            details["roe"] = {"value": roe_pct, "status": "weak"}

    net_margin = financials.get("net_margin")
    if net_margin is not None:
        margin_pct = net_margin * 100 if net_margin < 1 else net_margin
        if margin_pct > 20:
            score += 15
            details["net_margin"] = {"value": margin_pct, "status": "excellent"}
            reasons.append(f"Net Margin {margin_pct:.1f}%")
        elif margin_pct > 10:
            score += 8
            details["net_margin"] = {"value": margin_pct, "status": "good"}
        else:
            details["net_margin"] = {"value": margin_pct, "status": "weak"}

    # Growth Analysis
    revenue_growth = financials.get("revenue_growth")
    if revenue_growth is not None:
        growth_pct = revenue_growth * 100 if revenue_growth < 1 else revenue_growth
        if growth_pct > 10:
            score += 15
            details["revenue_growth"] = {"value": growth_pct, "status": "strong"}
            reasons.append(f"Revenue Growth {growth_pct:.1f}%")
        elif growth_pct > 0:
            score += 5
            details["revenue_growth"] = {"value": growth_pct, "status": "moderate"}
        else:
            details["revenue_growth"] = {"value": growth_pct, "status": "declining"}

    # Financial Health
    debt_equity = financials.get("debt_equity")
    if debt_equity is not None:
        if debt_equity < 0.5:
            score += 10
            details["debt_equity"] = {"value": debt_equity, "status": "healthy"}
            reasons.append("Low debt")
        elif debt_equity < 1.0:
            score += 5
            details["debt_equity"] = {"value": debt_equity, "status": "moderate"}
        else:
            details["debt_equity"] = {"value": debt_equity, "status": "high"}

    # Valuation
    pe_ratio = financials.get("pe_ratio")
    if pe_ratio is not None and pe_ratio > 0:
        if pe_ratio < 15:
            score += 10
            details["pe_ratio"] = {"value": pe_ratio, "status": "undervalued"}
        elif pe_ratio < 25:
            score += 5
            details["pe_ratio"] = {"value": pe_ratio, "status": "fair"}
        else:
            details["pe_ratio"] = {"value": pe_ratio, "status": "expensive"}

    # Generate Signal
    if score >= 60:
        signal = "bullish"
    elif score <= 40:
        signal = "bearish"
    else:
        signal = "neutral"

    confidence = min(score, 100)
    reasoning = " | ".join(reasons[:3]) if reasons else f"Overall score: {score}"

    return {
        "signal": signal,
        "confidence": confidence,
        "reasoning": reasoning,
        "details": details,
        "score": score
    }


# ============ Technical Analyst ============

def calculate_ema(prices: List[float], period: int) -> List[float]:
    """Calculate EMA"""
    if len(prices) < period:
        return []
    multiplier = 2 / (period + 1)
    ema = [sum(prices[:period]) / period]
    for price in prices[period:]:
        ema.append((price - ema[-1]) * multiplier + ema[-1])
    return ema


def calculate_rsi(prices: List[float], period: int = 14) -> float:
    """Calculate RSI"""
    if len(prices) < period + 1:
        return 50.0
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    gains = [d if d > 0 else 0 for d in deltas[-period:]]
    losses = [-d if d < 0 else 0 for d in deltas[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze_technical(prices_data: dict) -> dict:
    """
    Technical analysis (rule-based)
    
    Dimensions:
    - Trend: EMA crossover, ADX
    - Mean Reversion: RSI, Bollinger Bands
    - Momentum: 1/3/6 month momentum
    - Volatility: Historical volatility
    
    Returns:
        {
            "signal": "bullish/bearish/neutral",
            "confidence": 0-100,
            "reasoning": "...",
            "details": {...}
        }
    """
    closes = prices_data.get("close", [])
    
    if len(closes) < 20:
        return {
            "signal": "neutral",
            "confidence": 50,
            "reasoning": "Insufficient data for technical analysis",
            "details": {}
        }
    
    details = {}
    signals = {}
    
    # Filter None values
    closes = [c for c in closes if c is not None]
    if not closes:
        return {"signal": "neutral", "confidence": 50, "reasoning": "Invalid data", "details": {}}
    
    current_price = closes[-1]
    
    # 1. Trend Following (25% weight)
    ema8 = calculate_ema(closes, 8)
    ema21 = calculate_ema(closes, 21)
    
    trend_signal = 0
    if ema8 and ema21:
        if ema8[-1] > ema21[-1]:
            trend_signal = 1
            details["ema_trend"] = "bullish alignment"
        else:
            trend_signal = -1
            details["ema_trend"] = "bearish alignment"
    
    signals["trend"] = trend_signal * 0.25
    
    # 2. Mean Reversion (20% weight)
    rsi = calculate_rsi(closes)
    details["rsi"] = rsi
    
    mean_reversion_signal = 0
    if rsi < 30:
        mean_reversion_signal = 1
        details["rsi_status"] = "oversold"
    elif rsi > 70:
        mean_reversion_signal = -1
        details["rsi_status"] = "overbought"
    else:
        details["rsi_status"] = "neutral"
    
    signals["mean_reversion"] = mean_reversion_signal * 0.20
    
    # 3. Momentum (25% weight)
    def calc_momentum(prices, days):
        if len(prices) < days + 1:
            return 0.0
        return (prices[-1] - prices[-days-1]) / prices[-days-1] if prices[-days-1] else 0.0
    
    mom_1m = calc_momentum(closes, 20)
    details["momentum_1m"] = f"{mom_1m*100:.1f}%"
    
    momentum_signal = 1 if mom_1m > 0 else -1
    signals["momentum"] = momentum_signal * 0.25
    
    # 4. Volatility (15% weight) - lower volatility = higher confidence
    if len(closes) > 20:
        returns = [(closes[i] - closes[i-1]) / closes[i-1] for i in range(1, len(closes))]
        std_return = math.sqrt(sum((r - sum(returns)/len(returns))**2 for r in returns) / len(returns))
        annual_volatility = std_return * math.sqrt(252)
        details["annual_volatility"] = f"{annual_volatility*100:.1f}%"
        signals["volatility"] = -0.5 * 0.15 if annual_volatility > 0.4 else 0
    else:
        signals["volatility"] = 0
    
    # 5. Statistical Arbitrage (15% weight)
    sma_50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else sum(closes) / len(closes)
    deviation = (current_price - sma_50) / sma_50
    details["price_vs_sma50"] = f"{deviation*100:.1f}%"
    
    if deviation < -0.1:
        signals["stat_arb"] = 1 * 0.15
    elif deviation > 0.1:
        signals["stat_arb"] = -1 * 0.15
    else:
        signals["stat_arb"] = 0
    
    # Aggregate Signal
    total_signal = sum(signals.values())
    
    if total_signal > 0.2:
        signal = "bullish"
    elif total_signal < -0.2:
        signal = "bearish"
    else:
        signal = "neutral"
    
    confidence = min(abs(total_signal) * 200, 100)
    reasoning = f"Trend: {details.get('ema_trend', 'N/A')} | RSI: {rsi:.0f} | Momentum: {details.get('momentum_1m', 'N/A')}"
    
    return {
        "signal": signal,
        "confidence": confidence,
        "reasoning": reasoning,
        "details": details
    }


# ============ Risk Management ============

def classify_volatility(annual_volatility: float) -> Tuple[str, float]:
    """
    Classify volatility level
    
    Returns:
        (risk_level, max_position_pct)
    """
    if annual_volatility < 0.15:
        return ("Low", 0.25)
    elif annual_volatility < 0.30:
        return ("Medium", 0.20)
    elif annual_volatility < 0.50:
        return ("High", 0.15)
    else:
        return ("Very High", 0.10)


def calculate_volatility(prices: List[float]) -> float:
    """Calculate annualized volatility"""
    if len(prices) < 20:
        return 0.25
    prices = [p for p in prices if p is not None]
    if len(prices) < 20:
        return 0.25
    returns = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
    if not returns:
        return 0.25
    mean_return = sum(returns) / len(returns)
    variance = sum((r - mean_return) ** 2 for r in returns) / len(returns)
    return math.sqrt(variance) * math.sqrt(252)


def analyze_risk(prices_data: dict, portfolio: dict = None) -> dict:
    """
    Risk analysis
    
    Returns:
        {
            "volatility": 0.25,
            "risk_level": "Medium",
            "max_position_pct": 20,
            "reasoning": "..."
        }
    """
    closes = prices_data.get("close", [])
    closes = [c for c in closes if c is not None]
    
    if not closes:
        return {
            "volatility": 0.25,
            "risk_level": "Medium",
            "max_position_pct": 20,
            "reasoning": "Using default risk parameters"
        }
    
    volatility = calculate_volatility(closes)
    risk_level, max_position = classify_volatility(volatility)
    
    return {
        "volatility": volatility,
        "volatility_pct": f"{volatility*100:.1f}%",
        "risk_level": risk_level,
        "max_position_pct": max_position * 100,
        "reasoning": f"Annual volatility {volatility*100:.1f}%, Risk level: {risk_level}"
    }


# ============ Signal Aggregation ============

def aggregate_signals(signals: List[dict]) -> dict:
    """
    Aggregate multiple analyst signals
    
    Returns:
        {
            "signal": "bullish/bearish/neutral",
            "confidence": 0-100,
            "bullish_count": 3,
            "bearish_count": 1,
            "neutral_count": 2,
            "weighted_score": 0.35
        }
    """
    if not signals:
        return {
            "signal": "neutral",
            "confidence": 50,
            "bullish_count": 0,
            "bearish_count": 0,
            "neutral_count": 0,
            "weighted_score": 0
        }
    
    bullish_count = sum(1 for s in signals if s.get("signal") == "bullish")
    bearish_count = sum(1 for s in signals if s.get("signal") == "bearish")
    neutral_count = sum(1 for s in signals if s.get("signal") == "neutral")
    
    score = 0
    for s in signals:
        if s.get("signal") == "bullish":
            score += s.get("confidence", 50) / 100
        elif s.get("signal") == "bearish":
            score -= s.get("confidence", 50) / 100
    
    weighted_score = score / len(signals) if signals else 0
    
    if weighted_score > 0.2:
        signal = "bullish"
    elif weighted_score < -0.2:
        signal = "bearish"
    else:
        signal = "neutral"
    
    return {
        "signal": signal,
        "confidence": min(abs(weighted_score) * 200, 100),
        "bullish_count": bullish_count,
        "bearish_count": bearish_count,
        "neutral_count": neutral_count,
        "weighted_score": weighted_score
    }
