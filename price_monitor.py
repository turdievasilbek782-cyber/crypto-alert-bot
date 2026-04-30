import aiohttp
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Top 10 kriptolar (CoinGecko ID lari)
TOP_10_COINS = [
    "bitcoin", "ethereum", "tether", "binancecoin",
    "solana", "ripple", "usd-coin", "dogecoin",
    "cardano", "tron"
]

ALERT_THRESHOLD = 1.0  # ±1%

COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"


class PriceMonitor:
    def __init__(self):
        self.last_prices = {}       # {coin_id: price}
        self.alert_cooldown = {}    # {coin_id: datetime} — spam oldini olish

    # ============================================================
    # Dastlabki narxlarni yuklash
    # ============================================================
    async def load_initial_prices(self):
        prices = await self._fetch_prices()
        if prices:
            self.last_prices = prices
            logger.info(f"{len(prices)} ta kripto narxi yuklandi.")

    # ============================================================
    # Narxlarni API dan olish
    # ============================================================
    async def _fetch_prices(self) -> dict:
        params = {
            "ids": ",".join(TOP_10_COINS),
            "vs_currencies": "usd",
            "include_24hr_change": "true",
            "include_market_cap": "false"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    COINGECKO_URL,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status != 200:
                        logger.warning(f"API xatolik: {resp.status}")
                        return {}
                    data = await resp.json()

            result = {}
            for coin_id in TOP_10_COINS:
                if coin_id in data:
                    result[coin_id] = {
                        "price": data[coin_id].get("usd", 0),
                        "change_24h": data[coin_id].get("usd_24h_change", 0)
                    }
            return result

        except Exception as e:
            logger.error(f"Narx olishda xatolik: {e}")
            return {}

    # ============================================================
    # Narxlarni tekshirish va alert qaytarish
    # ============================================================
    async def check_and_get_alerts(self) -> list:
        new_prices = await self._fetch_prices()
        if not new_prices:
            return []

        alerts = []
        now = datetime.now()

        for coin_id, data in new_prices.items():
            new_price = data["price"]
            change_24h = data["change_24h"]

            # Oldingi narx yo'q bo'lsa — saqlash
            if coin_id not in self.last_prices:
                self.last_prices[coin_id] = data
                continue

            old_price = self.last_prices[coin_id]["price"]
            if old_price == 0:
                continue

            # % o'zgarishni hisoblash (so'nggi 1 daqiqa)
            change_pct = ((new_price - old_price) / old_price) * 100

            # Cooldown tekshirish (bir kripto uchun 5 daqiqada 1 marta)
            last_alert = self.alert_cooldown.get(coin_id)
            if last_alert:
                diff_seconds = (now - last_alert).total_seconds()
                if diff_seconds < 300:  # 5 daqiqa
                    self.last_prices[coin_id] = data
                    continue

            # Alert yuborish kerakmi?
            if abs(change_pct) >= ALERT_THRESHOLD:
                alert_text = self._format_alert(
                    coin_id, old_price, new_price, change_pct, change_24h
                )
                alerts.append(alert_text)
                self.alert_cooldown[coin_id] = now

            # Narxni yangilash
            self.last_prices[coin_id] = data

        return alerts

    # ============================================================
    # Alert xabar formati
    # ============================================================
    def _format_alert(
        self, coin_id, old_price, new_price, change_pct, change_24h
    ) -> str:
        name_map = {
            "bitcoin": ("Bitcoin", "BTC"),
            "ethereum": ("Ethereum", "ETH"),
            "tether": ("Tether", "USDT"),
            "binancecoin": ("BNB", "BNB"),
            "solana": ("Solana", "SOL"),
            "ripple": ("XRP", "XRP"),
            "usd-coin": ("USD Coin", "USDC"),
            "dogecoin": ("Dogecoin", "DOGE"),
            "cardano": ("Cardano", "ADA"),
            "tron": ("TRON", "TRX"),
        }

        name, symbol = name_map.get(coin_id, (coin_id.upper(), coin_id.upper()))

        # Ko'tarildi yoki tushdi
        if change_pct > 0:
            direction = "🟢 KO'TARILDI"
            arrow = "📈"
        else:
            direction = "🔴 TUSHDI"
            arrow = "📉"

        # Narx formatlash
        def fmt(p):
            if p >= 1:
                return f"${p:,.2f}"
            elif p >= 0.01:
                return f"${p:.4f}"
            else:
                return f"${p:.6f}"

        # 24 soatlik o'zgarish
        c24 = f"+{change_24h:.2f}%" if change_24h >= 0 else f"{change_24h:.2f}%"
        c1m = f"+{change_pct:.2f}%" if change_pct >= 0 else f"{change_pct:.2f}%"

        now_str = datetime.now().strftime("%H:%M:%S")

        return (
            f"{arrow} <b>{name} ({symbol}) {direction}</b>\n\n"
            f"💵 Oldingi: <b>{fmt(old_price)}</b>\n"
            f"💰 Hozir:   <b>{fmt(new_price)}</b>\n\n"
            f"⚡️ 1 daqiqada: <b>{c1m}</b>\n"
            f"📊 24 soatda:  <b>{c24}</b>\n\n"
            f"🕐 {now_str}"
        )

    # ============================================================
    # Hozirgi narxlar matni
    # ============================================================
    async def get_current_prices_text(self) -> str:
        prices = await self._fetch_prices()
        if not prices:
            return "❌ Narxlarni olishda xatolik."

        name_map = {
            "bitcoin": ("Bitcoin", "BTC"),
            "ethereum": ("Ethereum", "ETH"),
            "tether": ("Tether", "USDT"),
            "binancecoin": ("BNB", "BNB"),
            "solana": ("Solana", "SOL"),
            "ripple": ("XRP", "XRP"),
            "usd-coin": ("USD Coin", "USDC"),
            "dogecoin": ("Dogecoin", "DOGE"),
            "cardano": ("Cardano", "ADA"),
            "tron": ("TRON", "TRX"),
        }

        now = datetime.now().strftime("%H:%M:%S")
        lines = [f"📊 <b>Top 10 Narxlar</b> ({now})\n"]

        for i, coin_id in enumerate(TOP_10_COINS, 1):
            if coin_id not in prices:
                continue
            name, symbol = name_map.get(coin_id, (coin_id, coin_id))
            p = prices[coin_id]["price"]
            c = prices[coin_id]["change_24h"]

            if p >= 1:
                price_str = f"${p:,.2f}"
            elif p >= 0.01:
                price_str = f"${p:.4f}"
            else:
                price_str = f"${p:.6f}"

            emoji = "🟢" if c >= 0 else "🔴"
            c_str = f"+{c:.2f}%" if c >= 0 else f"{c:.2f}%"

            lines.append(f"{i}. {emoji} <b>{symbol}</b>: {price_str} ({c_str})")

        return "\n".join(lines)
