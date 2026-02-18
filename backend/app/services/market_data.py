"""Market data service - pluggable data source for real-time and historical prices."""

from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import httpx

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("market_data")


class BaseDataSource(ABC):
    """Abstract base class for market data sources."""

    @abstractmethod
    async def get_current_price(self, symbol: str) -> Optional[float]:
        pass

    @abstractmethod
    async def get_option_price(
        self, symbol: str, strike: float, expiry: str, option_type: str
    ) -> Optional[float]:
        pass

    @abstractmethod
    async def get_historical_data(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        pass


class YFinanceDataSource(BaseDataSource):
    """Yahoo Finance data source (free)."""

    async def get_current_price(self, symbol: str) -> Optional[float]:
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info
            price = getattr(info, 'last_price', None) or getattr(info, 'previous_close', None)
            if price:
                return float(price)
            # Fallback to history
            hist = ticker.history(period="1d")
            if not hist.empty:
                return float(hist['Close'].iloc[-1])
            return None
        except Exception as e:
            logger.error(f"yfinance error for {symbol}: {e}")
            return None

    async def get_option_price(
        self, symbol: str, strike: float, expiry: str, option_type: str
    ) -> Optional[float]:
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            # Get option chain for the expiry date
            chain = ticker.option_chain(expiry)
            if option_type == "call":
                options = chain.calls
            else:
                options = chain.puts

            # Find the closest strike
            if options.empty:
                return None
            closest = options.iloc[(options['strike'] - strike).abs().argsort()[:1]]
            return float(closest['lastPrice'].iloc[0])
        except Exception as e:
            logger.error(f"yfinance option error for {symbol}: {e}")
            return None

    async def get_historical_data(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(start=start, end=end, interval=interval)
            records = []
            for idx, row in hist.iterrows():
                records.append({
                    "date": idx.isoformat(),
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"]),
                })
            return records
        except Exception as e:
            logger.error(f"yfinance historical error for {symbol}: {e}")
            return []


class EODHDDataSource(BaseDataSource):
    """EODHD market data source (paid API)."""

    def __init__(self):
        self.api_key = settings.EODHD_API_KEY
        self.base_url = "https://eodhd.com/api"

    async def get_current_price(self, symbol: str) -> Optional[float]:
        if not self.api_key:
            return None
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"{self.base_url}/real-time/{symbol}.US",
                    params={"api_token": self.api_key, "fmt": "json"},
                    timeout=10,
                )
                data = resp.json()
                return float(data.get("close", 0))
        except Exception as e:
            logger.error(f"EODHD error for {symbol}: {e}")
            return None

    async def get_option_price(
        self, symbol: str, strike: float, expiry: str, option_type: str
    ) -> Optional[float]:
        if not self.api_key:
            return None
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"{self.base_url}/options/{symbol}.US",
                    params={
                        "api_token": self.api_key,
                        "fmt": "json",
                        "from": expiry,
                        "to": expiry,
                    },
                    timeout=10,
                )
                data = resp.json()
                # Find matching option
                for opt in data.get("data", []):
                    if (abs(opt.get("strike", 0) - strike) < 0.01 and
                            opt.get("type", "").lower() == option_type.lower()):
                        return float(opt.get("lastPrice", 0))
                return None
        except Exception as e:
            logger.error(f"EODHD option error for {symbol}: {e}")
            return None

    async def get_historical_data(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        if not self.api_key:
            return []
        try:
            period_map = {"1d": "d", "1wk": "w", "1mo": "m"}
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"{self.base_url}/eod/{symbol}.US",
                    params={
                        "api_token": self.api_key,
                        "fmt": "json",
                        "from": start,
                        "to": end,
                        "period": period_map.get(interval, "d"),
                    },
                    timeout=15,
                )
                data = resp.json()
                return [
                    {
                        "date": d["date"],
                        "open": d["open"],
                        "high": d["high"],
                        "low": d["low"],
                        "close": d["close"],
                        "volume": d["volume"],
                    }
                    for d in data
                ]
        except Exception as e:
            logger.error(f"EODHD historical error for {symbol}: {e}")
            return []


class MarketDataService:
    """Main market data service with fallback between multiple sources.
    
    Recommended data sources:
    1. yfinance - Free, good for stocks/options, slight delay
    2. EODHD - Affordable, good historical data, real-time available
    3. Alpha Vantage - Free tier, good for basic needs
    4. Polygon.io - Professional-grade, best real-time data
    
    The service tries the preferred source first, then falls back to alternatives.
    """

    def __init__(self):
        self.sources: Dict[str, BaseDataSource] = {
            "yfinance": YFinanceDataSource(),
            "eodhd": EODHDDataSource(),
        }
        self.preferred = settings.PREFERRED_DATA_SOURCE
        self._price_cache: Dict[str, tuple] = {}  # symbol -> (price, timestamp)
        self._cache_ttl = 30  # seconds

    async def get_current_price(
        self, symbol: str, instrument_type: str = "stock",
        strike: float = None, expiry: str = None
    ) -> Optional[float]:
        """Get current price with caching and fallback."""
        cache_key = f"{symbol}:{instrument_type}:{strike}:{expiry}"

        # Check cache
        if cache_key in self._price_cache:
            price, ts = self._price_cache[cache_key]
            if (datetime.utcnow() - ts).seconds < self._cache_ttl:
                return price

        # Try preferred source, then fallback
        price = None
        sources_to_try = [self.preferred] + [
            s for s in self.sources if s != self.preferred
        ]

        for source_name in sources_to_try:
            source = self.sources.get(source_name)
            if not source:
                continue

            try:
                if instrument_type in ("call", "put") and strike and expiry:
                    price = await source.get_option_price(symbol, strike, expiry, instrument_type)
                else:
                    price = await source.get_current_price(symbol)

                if price is not None:
                    self._price_cache[cache_key] = (price, datetime.utcnow())
                    return price
            except Exception as e:
                logger.warning(f"Data source {source_name} failed for {symbol}: {e}")
                continue

        logger.error(f"All data sources failed for {symbol}")
        return None

    async def get_historical_data(
        self, symbol: str, days: int = 30, interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        """Get historical price data."""
        end = datetime.utcnow().strftime("%Y-%m-%d")
        start = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")

        for source_name in [self.preferred] + list(self.sources.keys()):
            source = self.sources.get(source_name)
            if not source:
                continue
            data = await source.get_historical_data(symbol, start, end, interval)
            if data:
                return data

        return []


# Singleton instance
market_data_service = MarketDataService()
