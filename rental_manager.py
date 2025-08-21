# rental_manager.py
import time
import json
import logging
from typing import Dict, List, Optional
import config

logger = logging.getLogger(__name__)

class SteamAccount:
    def __init__(self, login: str, password: str, shared_secret: str, lot_id: int):
        self.login = login
        self.password = password
        self.shared_secret = shared_secret
        self.lot_id = lot_id
        self.rental_end_time = 0
        self.current_order_id = None
        self.extends_used = 0

    def is_free(self) -> bool:
        return self.rental_end_time <= time.time()

    def change_password(self):
        # Реализация смены пароля через утилиту
        import subprocess
        try:
            result = subprocess.run([
                'python', config.PASSWORD_CHANGER_PATH,
                self.login, self.password
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                new_password = result.stdout.strip()
                self.password = new_password
                return True
            return False
        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return False

class RentalManager:
    def __init__(self):
        self.steam_accounts: List[SteamAccount] = []
        self.rentals: Dict[str, SteamAccount] = {}
        self.load_accounts()

    def load_accounts(self):
        try:
            with open('steam_accounts.json', 'r') as f:
                accounts_data = json.load(f)
                for acc in accounts_data:
                    self.steam_accounts.append(SteamAccount(
                        acc['login'], acc['password'], 
                        acc['shared_secret'], acc['lot_id']
                    ))
        except FileNotFoundError:
            logger.warning("steam_accounts.json not found")

    def assign_rental(self, order_id: str, hours: int) -> Optional[SteamAccount]:
        for account in self.steam_accounts:
            if account.is_free() and account.lot_id == config.STEAM_RENTAL_LOT_ID:
                account.rental_end_time = time.time() + hours * 3600
                account.current_order_id = order_id
                account.extends_used = 0
                self.rentals[order_id] = account
                return account
        return None

    def get_rental(self, order_id: str) -> Optional[SteamAccount]:
        return self.rentals.get(order_id)

    def extend_rental(self, order_id: str) -> bool:
        account = self.rentals.get(order_id)
        if account and account.extends_used < config.RENTAL_EXTEND_LIMIT:
            time_left = account.rental_end_time - time.time()
            if time_left < config.RENTAL_WARNING_TIME:
                account.rental_end_time += config.RENTAL_EXTEND_TIME
                account.extends_used += 1
                return True
        return False

    def free_account(self, order_id: str):
        account = self.rentals.get(order_id)
        if account:
            account.change_password()
            account.rental_end_time = 0
            account.current_order_id = None
            del self.rentals[order_id]

    def get_free_accounts_count(self) -> int:
        return sum(1 for acc in self.steam_accounts 
                  if acc.is_free() and acc.lot_id == config.STEAM_RENTAL_LOT_ID)

    def get_next_free_time(self) -> Optional[float]:
        times = [acc.rental_end_time for acc in self.steam_accounts 
                if not acc.is_free() and acc.lot_id == config.STEAM_RENTAL_LOT_ID]
        return min(times) if times else None