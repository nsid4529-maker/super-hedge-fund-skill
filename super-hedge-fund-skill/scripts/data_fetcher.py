"""
AI Hedge Fund - Data Fetcher Module
Multi-source stock data fetching
"""

import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from typing import Optional

# Data cache
_cache = {}
_CACHE_TTL = 3600  # 1 hour


def _get_cache_key(ticker: str, data_type: str) -> str:
    return f"{ticker}_{data_type}_{datetime.now().strftime('%Y%m%d%H')}"


def _fetch_url(url: str, headers: dict = None) -> dict:
    """Generic URL fetch function"""
    if headers is None:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
    
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode())


def get_prices_yahoo(ticker: str, days: int = 60) -> dict:
    """
    Fetch historical price data from Yahoo Finance
    
    Args:
        ticker: Stock symbol
        days: Number of days to fetch
    
    Returns:
        {
            "ticker": "AAPL",
            "dates": [...],
            "open": [...],
            "high": [...],
            "low": [...],
            "close": [...],
            "volume": [...],
            "success": True
        }
    """
    cache_key = _get_cache_key(ticker, f"prices_{days}")
    if cache_key in _cache:
        return _cache[cache_key]
    
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        params = {
            "range": f"{max(days, 120)}d",
            "interval": "1d",
            "includePrePost": "false"
        }
        full_url = f"{url}?{urllib.parse.urlencode(params)}"
        
        data = _fetch_url(full_url)
        
        if "chart" not in data or "result" not in data["chart"]:
            return {"success": False, "error": "No data found", "ticker": ticker}
        
        result = data["chart"]["result"][0]
        timestamps = result.get("timestamp", [])
        quote = result.get("indicators", {}).get("quote", [{}])[0]
        
        dates = [datetime.fromtimestamp(ts).strftime("%Y-%m-%d") for ts in timestamps[-days:]]
        
        prices_data = {
            "ticker": ticker,
            "dates": dates,
            "open": quote.get("open", [])[-days:],
            "high": quote.get("high", [])[-days:],
            "low": quote.get("low", [])[-days:],
            "close": quote.get("close", [])[-days:],
            "volume": quote.get("volume", [])[-days:],
            "success": True
        }
        
        _cache[cache_key] = prices_data
        return prices_data
    
    except Exception as e:
        return {"success": False, "error": str(e), "ticker": ticker}


def get_financials_yahoo(ticker: str) -> dict:
    """
    Fetch financial metrics from Yahoo Finance
    
    Returns:
        {
            "ticker": "AAPL",
            "market_cap": 3000000000000,
            "pe_ratio": 28.5,
            "pb_ratio": 45.2,
            "roe": 0.285,
            "net_margin": 0.253,
            "operating_margin": 0.285,
            "debt_equity": 0.45,
            "current_ratio": 0.85,
            "revenue_growth": 0.082,
            "earnings_growth": 0.115,
            "dividend_yield": 0.005,
            "beta": 1.25,
            "success": True
        }
    """
    cache_key = _get_cache_key(ticker, "financials")
    if cache_key in _cache:
        return _cache[cache_key]
    
    try:
        url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{ticker}"
        params = {"modules": "financialData,defaultKeyStatistics,price,earnings"}
        full_url = f"{url}?{urllib.parse.urlencode(params)}"
        
        data = _fetch_url(full_url)
        
        if "quoteSummary" not in data or "result" not in data["quoteSummary"]:
            return {"success": False, "error": "No financial data found", "ticker": ticker}
        
        result = data["quoteSummary"]["result"][0]
        financial_data = result.get("financialData", {})
        key_stats = result.get("defaultKeyStatistics", {})
        price_data = result.get("price", {})
        
        def safe_get(d, *keys, default=None):
            """Safely get nested dict value"""
            for key in keys:
                if isinstance(d, dict) and key in d:
                    d = d[key]
                else:
                    return default
            return d
        
        financials = {
            "ticker": ticker,
            "company_name": price_data.get("shortName", ticker),
            "market_cap": safe_get(price_data, "marketCap"),
            "current_price": safe_get(price_data, "regularMarketPrice"),
            "pe_ratio": safe_get(key_stats, "trailingPE"),
            "forward_pe": safe_get(key_stats, "forwardPE"),
            "pb_ratio": safe_get(key_stats, "priceToBook"),
            "ps_ratio": safe_get(key_stats, "priceToSalesTrailing12Months"),
            "roe": safe_get(key_stats, "returnOnEquity"),
            "roa": safe_get(key_stats, "returnOnAssets"),
            "net_margin": safe_get(financial_data, "profitMargins"),
            "operating_margin": safe_get(financial_data, "operatingMargins"),
            "gross_margin": safe_get(financial_data, "grossMargins"),
            "ebitda_margin": safe_get(key_stats, "ebitdaMargins"),
            "debt_equity": safe_get(financial_data, "debtToEquity"),
            "current_ratio": safe_get(financial_data, "currentRatio"),
            "quick_ratio": safe_get(financial_data, "quickRatio"),
            "revenue_growth": safe_get(financial_data, "revenueGrowth"),
            "earnings_growth": safe_get(key_stats, "earningsGrowth"),
            "revenue_ttm": safe_get(financial_data, "totalRevenue"),
            "net_income_ttm": safe_get(financial_data, "netIncomeToCommon"),
            "ebitda": safe_get(financial_data, "ebitda"),
            "free_cashflow": safe_get(financial_data, "freeCashflow"),
            "operating_cashflow": safe_get(financial_data, "operatingCashflow"),
            "capital_expenditure": safe_get(financial_data, "capitalExpenditure"),
            "total_debt": safe_get(financial_data, "totalDebt"),
            "total_cash": safe_get(financial_data, "totalCash"),
            "total_assets": safe_get(financial_data, "totalAssets"),
            "total_liabilities": safe_get(financial_data, "totalLiab"),
            "book_value": safe_get(key_stats, "bookValue"),
            "shares_outstanding": safe_get(key_stats, "sharesOutstanding"),
            "dividend_yield": safe_get(key_stats, "trailingAnnualDividendYield"),
            "beta": safe_get(key_stats, "beta"),
            "52_week_high": safe_get(financial_data, "fiftyTwoWeekHigh"),
            "52_week_low": safe_get(financial_data, "fiftyTwoWeekLow"),
            "success": True
        }
        
        # Clean None values and convert types
        for key in financials:
            if financials[key] is None:
                continue
            if isinstance(financials[key], dict) and "raw" in financials[key]:
                financials[key] = financials[key]["raw"]
        
        _cache[cache_key] = financials
        return financials
    
    except Exception as e:
        return {"success": False, "error": str(e), "ticker": ticker}


def get_news_yahoo(ticker: str, limit: int = 5) -> list:
    """
    Fetch news from Yahoo Finance
    
    Returns:
        [
            {
                "title": "Apple announces new product...",
                "publisher": "Reuters",
                "date": "2024-03-15",
                "url": "https://..."
            },
            ...
        ]
    """
    cache_key = _get_cache_key(ticker, f"news_{limit}")
    if cache_key in _cache:
        return _cache[cache_key]
    
    try:
        url = f"https://query1.finance.yahoo.com/v1/finance/search"
        params = {
            "q": ticker,
            "newsCount": str(limit),
            "enableFuzzyQuery": "false",
            "quotesCount": "0"
        }
        full_url = f"{url}?{urllib.parse.urlencode(params)}"
        
        data = _fetch_url(full_url)
        
        news_items = []
        for item in data.get("news", [])[:limit]:
            news_items.append({
                "title": item.get("title", ""),
                "publisher": item.get("publisher", ""),
                "date": datetime.fromtimestamp(item.get("providerPublishTime", 0)).strftime("%Y-%m-%d"),
                "url": item.get("link", ""),
                "summary": item.get("summary", "")
            })
        
        _cache[cache_key] = news_items
        return news_items
    
    except Exception as e:
        return []


def get_insider_trades_yahoo(ticker: str, limit: int = 10) -> list:
    """
    Fetch insider trading data (simplified version)
    
    Returns:
        [
            {
                "insider": "Tim Cook",
                "position": "CEO",
                "transaction_type": "Sell",
                "shares": 10000,
                "date": "2024-03-01",
                "price": 175.50
            },
            ...
        ]
    """
    # Yahoo Finance doesn't directly provide insider trading data
    # Returns empty list; actual implementation may need other data sources
    return []


def get_all_data(ticker: str, days: int = 60) -> dict:
    """
    Fetch all data for a ticker
    
    Returns:
        {
            "ticker": "AAPL",
            "prices": {...},
            "financials": {...},
            "news": [...],
            "insider_trades": [...],
            "success": True
        }
    """
    prices = get_prices_yahoo(ticker, days)
    financials = get_financials_yahoo(ticker)
    news = get_news_yahoo(ticker)
    insider_trades = get_insider_trades_yahoo(ticker)
    
    success = prices.get("success", False) and financials.get("success", False)
    
    return {
        "ticker": ticker,
        "prices": prices,
        "financials": financials,
        "news": news,
        "insider_trades": insider_trades,
        "success": success
    }


if __name__ == "__main__":
    # Test
    print("Testing data fetcher...")
    
    # Test price data
    prices = get_prices_yahoo("AAPL", 60)
    print(f"Prices for AAPL: {len(prices.get('dates', []))} days")
    
    # Test financial data
    financials = get_financials_yahoo("AAPL")
    print(f"Financials for AAPL: P/E = {financials.get('pe_ratio', 'N/A')}")
    
    # Test news
    news = get_news_yahoo("AAPL", 3)
    print(f"News for AAPL: {len(news)} articles")
    for n in news:
        print(f"  - {n['title']}")
