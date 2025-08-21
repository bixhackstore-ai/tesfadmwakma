# config.py
import os

# FunPay API
FUNPAY_GOLDEN_KEY = os.getenv("FUNPAY_GOLDEN_KEY", "nt6ucywqb4imyt7kyvonw6ra9kjk50xp")
FUNPAY_USER_AGENT = os.getenv("FUNPAY_USER_AGENT", "your_user_agent_here")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "your_telegram_bot_token")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "your_telegram_chat_id")

# ID лота аренды Steam аккаунтов
STEAM_RENTAL_LOT_ID = 49722621  # Замените на реальный ID лота

# Настройки аренды
RENTAL_EXTEND_LIMIT = 3
RENTAL_EXTEND_TIME = 20 * 60  # 20 минут в секундах
RENTAL_WARNING_TIME = 10 * 60  # 10 минут в секундах

# Путь к утилите смены пароля
PASSWORD_CHANGER_PATH = "steam-password-change-master/password_changer.py"