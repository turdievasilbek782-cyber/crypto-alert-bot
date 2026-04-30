import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")

# Xabarlar yuboriladigan kanal yoki chat ID
# Kanal uchun: "-1001234567890"
# Shaxsiy chat uchun: "123456789"
CHANNEL_ID = os.getenv("CHANNEL_ID", "YOUR_CHANNEL_OR_CHAT_ID")
