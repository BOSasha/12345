import re
import requests
import logging
from urllib.parse import quote
from datetime import datetime

logger = logging.getLogger(__name__)

class DDStatsHelper:
    def __init__(self, cache_timeout=60):
        self.ddstats_cache = {}
        self.cache_timeout = cache_timeout

    def normalize_map_name(self, name: str):
        return re.sub(r'[^\w\s]', '', name).lower().strip()

    def get_ddstats_data(self, player: str):
        now = datetime.now().timestamp()

        if player in self.ddstats_cache:
            data, timestamp = self.ddstats_cache[player]
            if now - timestamp < self.cache_timeout:
                return data

        try:
            url = f"https://ddstats.tw/player/json?player={quote(player)}"
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            self.ddstats_cache[player] = (data, now)
            return data
        except Exception as e:
            logger.error(f"Ошибка запроса к DDStats: {e}")
            return None
