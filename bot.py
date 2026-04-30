import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from price_monitor import PriceMonitor
from config import BOT_TOKEN, CHANNEL_ID

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
monitor = PriceMonitor()
scheduler = AsyncIOScheduler()


# ============================================================
# /start
# ============================================================
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    text = (
        "📡 <b>Crypto Price Alert Bot</b>\n\n"
        "Bot avtomatik ishlaydi:\n"
        "🔴 Narx <b>-1%</b> tushsa — darhol xabar\n"
        "🟢 Narx <b>+1%</b> ko'tarilsa — darhol xabar\n\n"
        "Kuzatilayotgan kriptolar: <b>Top 10</b>\n"
        "Tekshirish intervali: har <b>60 soniya</b>\n\n"
        "/prices — Hozirgi narxlar\n"
        "/status — Bot holati"
    )
    await message.answer(text, parse_mode="HTML")


# ============================================================
# /prices — hozirgi narxlar
# ============================================================
@dp.message(Command("prices"))
async def prices_handler(message: types.Message):
    await message.answer("⏳ Yuklanmoqda...")
    text = await monitor.get_current_prices_text()
    await message.answer(text, parse_mode="HTML")


# ============================================================
# /status
# ============================================================
@dp.message(Command("status"))
async def status_handler(message: types.Message):
    count = len(monitor.last_prices)
    text = (
        f"✅ <b>Bot faol</b>\n\n"
        f"📊 Kuzatilayotgan: <b>{count} ta kripto</b>\n"
        f"⏱ Interval: <b>60 soniya</b>\n"
        f"📉📈 Chegara: <b>±1%</b>"
    )
    await message.answer(text, parse_mode="HTML")


# ============================================================
# Asosiy monitoring task
# ============================================================
async def check_prices_job():
    """Har 60 soniyada narxlarni tekshirish"""
    alerts = await monitor.check_and_get_alerts()
    for alert_text in alerts:
        try:
            await bot.send_message(
                chat_id=CHANNEL_ID,
                text=alert_text,
                parse_mode="HTML"
            )
            await asyncio.sleep(0.5)  # Flood limit uchun
        except Exception as e:
            logger.error(f"Xabar yuborishda xatolik: {e}")


# ============================================================
# MAIN
# ============================================================
async def main():
    logger.info("Bot ishga tushdi!")

    # Scheduler — har 60 soniyada narx tekshirish
    scheduler.add_job(
        check_prices_job,
        trigger="interval",
        seconds=60,
        id="price_check"
    )
    scheduler.start()

    # Birinchi narxlarni yuklash
    await monitor.load_initial_prices()
    logger.info("Dastlabki narxlar yuklandi.")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
