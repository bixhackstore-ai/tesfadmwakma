# main.py
import logging
import time
import re
from datetime import datetime
from FunPayAPI.account import Account
from FunPayAPI.updater.runner import Runner
from FunPayAPI.types import Message, OrderShortcut
from FunPayAPI.updater.events import NewMessageEvent, NewOrderEvent
from rental_manager import RentalManager
from telegram_bot import send_telegram_message
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

rental_manager = RentalManager()
account = Account(config.FUNPAY_GOLDEN_KEY, config.FUNPAY_USER_AGENT)
account.get()

if not account.username:
    logger.error("Account is not logged in.")

logger.info(f" Авторизован как: {account.username}")
logger.info(f" Баланс аккаунта: {account.total_balance}Р")

runner = Runner(account)

def handle_message(message: Message):
    if not isinstance(message.chat_id, int):
        return

    text = message.text.strip().lower()
    order_id = extract_order_id(message.chat_id)

    if text.startswith('!help'):
        send_help(message.chat_id)
    elif text.startswith('!extratime'):
        handle_extratime(message.chat_id, order_id)
    elif text.startswith('!admin'):
        handle_admin(message.chat_id, order_id)
    elif text.startswith('!code'):
        handle_code(message.chat_id, text, order_id)
    elif text.startswith('!free'):
        handle_free(message.chat_id)

def extract_order_id(chat_id: int) -> str:
    # Преобразование chat_id в order_id
    return f"ORDER{chat_id}"

def send_help(chat_id: int):
    help_text = (
        "Доступные команды:\n"
        "!help - показать справку\n"
        "!extratime - продлить аренду (+20 мин, макс 3 раза)\n"
        "!admin - вызвать администратора\n"
        "!code <order_id> - получить код Steam Guard\n"
        "!free - показать свободные аккаунты"
    )
    account.send_message(chat_id, help_text)

def handle_extratime(chat_id: int, order_id: str):
    if rental_manager.extend_rental(order_id):
        account.send_message(chat_id, "Аренда продлена на 20 минут!")
    else:
        account.send_message(chat_id, 
            "Невозможно продлить аренду. Проверьте: \n"
            "- Аренда должна быть активна\n"
            "- До конца аренды < 10 минут\n"
            "- Не превышен лимит продлений (3 раза)\n"
            "За злоупотребление системой последует блокировка!"
        )

def handle_admin(chat_id: int, order_id: str):
    account_data = rental_manager.get_rental(order_id)
    if account_data:
        message = f"Админ required! Order: {order_id}, Account: {account_data.login}"
    else:
        message = f"Админ required! Order: {order_id}"
    
    if send_telegram_message(message):
        account.send_message(chat_id, "Администратор уведомлен!")
    else:
        account.send_message(chat_id, "Ошибка связи с администратором")

def handle_code(chat_id: int, text: str, order_id: str):
    match = re.search(r'!code\s+(\S+)', text)
    if not match:
        account.send_message(chat_id, "Использование: !code <order_id>")
        return

    target_order_id = match.group(1)
    account_data = rental_manager.get_rental(target_order_id)
    
    if not account_data:
        account.send_message(chat_id, "Аренда не найдена или не активна")
        return

    if account_data.current_order_id != order_id:
        account.send_message(chat_id, "Этот заказ не принадлежит вам")
        return

    code = account_data.get_steam_guard_code()
    account.send_message(chat_id, f"Код Steam Guard: {code}")

def handle_free(chat_id: int):
    free_count = rental_manager.get_free_accounts_count()
    next_free = rental_manager.get_next_free_time()
    
    if free_count > 0:
        message = f"Свободных аккаунтов: {free_count}"
    else:
        wait_time = next_free - time.time()
        wait_hours = int(wait_time // 3600)
        wait_minutes = int((wait_time % 3600) // 60)
        message = (f"Нет свободных аккаунтов. "
                  f"Ближайший освободится через {wait_hours}ч {wait_minutes}мин")
    
    account.send_message(chat_id, message)

def handle_new_order(order: OrderShortcut):
    if order.subcategory and order.subcategory.id != config.STEAM_RENTAL_LOT_ID:
        return

    hours = order.amount or 1
    account_data = rental_manager.assign_rental(order.id, hours)
    
    if account_data:
        message = (f"Аренда на {hours} час(ов) активирована!\n"
                  f"Логин: {account_data.login}\n"
                  f"Пароль: {account_data.password}\n\n"
                  f"Используйте !code {order.id} для получения кода Steam Guard")
    else:
        message = "Нет свободных аккаунтов. Обратитесь к администратору"
    
    account.send_message(order.chat_id, message)

def check_expired_rentals():
    while True:
        current_time = time.time()
        for order_id, account_data in list(rental_manager.rentals.items()):
            if account_data.rental_end_time <= current_time:
                rental_manager.free_account(order_id)
                logger.info(f"Rental expired: {order_id}")
        time.sleep(60)

# Запуск проверки просроченных аренд
import threading
threading.Thread(target=check_expired_rentals, daemon=True).start()

# Основной цикл обработки событий
for event in runner.listen():
    if isinstance(event, NewMessageEvent):
        handle_message(event.message)
    elif isinstance(event, NewOrderEvent):
        handle_new_order(event.order)