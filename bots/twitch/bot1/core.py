from twitchio.ext import commands
from utils import setup_logger
import requests
import google.generativeai as genai
import re
from urllib.parse import quote
import asyncio
import json
from datetime import datetime

NICKNAME = "botfrush"
CHANNEL = "bosasha"
TOKEN = "kr3dj6lhcol3sjzrpny87jp4hnpr4b"
GEMINI_API_KEY = "AIzaSyCM5eFSCu_Gwweied4ozup1uxVwhmJZuuE"

logger = setup_logger("TwitchBot-ShenFRusH")

# Настройка Google Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

class TwitchBot(commands.Bot):
    def __init__(self):
        super().__init__(
            token=TOKEN,
            prefix="!",
            initial_channels=[CHANNEL]
        )
        self.banned_words = self.load_banned_words()
        self.ddstats_cache = {}
        self.cache_timeout = 300

    def load_banned_words(self, filepath="banwords.txt"):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return [line.strip().lower() for line in f if line.strip()]
        except Exception as e:
            logger.error(f"Ошибка загрузки banwords.txt: {e}")
            return []

    def normalize_map_name(self, name):
        return re.sub(r'[^\w\s]', '', name).lower().strip()

    async def get_ddstats_data(self, player):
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

    async def event_ready(self):
        logger.info(f"TwitchBOT запущен как {self.nick}")

    async def respond_with_gpt(self, message):
        user = message.author.name
        content = message.content

        prompt = (
            f"Ты Twitch-чат бот, верный слуга ShenFRusH, созданный BOSasha. "
            f"Отвечай коротко (15 слов максимум!), с лёгким юмором и дружелюбной подколкой, "
            f"подстраивайся под тон сообщения, избегай запретных тем Twitch. "
            f"Сообщение: «{content}». Ответ:"
        )

        try:
            response = await asyncio.to_thread(model.generate_content, prompt)
            reply = response.text.strip()
            if reply:
                await message.channel.send(reply)
            else:
                await message.channel.send(f"{user}, что-то пошло не так, попробуй позже.")
        except Exception as e:
            logger.error(f"Ошибка Gemini: {e}")
            await message.channel.send(f"{user}, ошибка при обращении к ИИ.")

    async def event_message(self, message):
        if message.echo:
            return

        user = message.author.name
        text = message.content.lower()

        if not message.author.is_mod and not message.author.is_broadcaster:
            for word in self.banned_words:
                if word in text:
                    await message.channel.send(f"/timeout {user} 300 Использование запрещённых слов")
                    logger.warning(f"Забанен {user} за слово: {word}")
                    return

        await self.handle_commands(message)

    @commands.command(name="gpt", aliases=["гпт"])
    async def gpt_command(self, ctx):
        content = ctx.message.content.partition(' ')[2].strip()
        if not content:
            await ctx.send(f"{ctx.author.name}, напиши, что хочешь спросить.")
            return

        await ctx.send(f"{ctx.author.name}, думаю...")
        await self.respond_with_gpt(ctx.message)

    @commands.command(name="secret", aliases=["секрет"])
    async def secret_command(self, ctx):
        if ctx.author.is_subscriber or ctx.author.is_mod or ctx.author.is_broadcaster:
            await ctx.send("🤫 Это секретная команда только для своих! Только не рассказывай никому! 😉")
        else:
            await ctx.send(f"{ctx.author.name}, у тебя нет доступа к этой команде 😢")

    @commands.command(name="links", aliases=["ссылки"])
    async def links_command(self, ctx):
        await ctx.send("Все мои ссылки в одном месте: https://shenfrushg.ru")

    @commands.command(name="pts", aliases=["птс"])
    async def pts_command(self, ctx):
        args = ctx.message.content.split()[1:] if len(ctx.message.content.split()) > 1 else []
        player = " ".join(args) if args else "BOSasha"
        
        try:
            data = await self.get_ddstats_data(player)
            if not data:
                await ctx.send(f"{ctx.author.name}: Игрок {player} не найден или данные недоступны")
                return

            profile = data.get("profile", {})
            general = data.get("general_activity", {})
            name = profile.get("name", player)
            points = profile.get("points", 0)
            hours = round(general.get("total_seconds_played", 0) / 3600, 1)
            await ctx.send(f"{name}: {points} птс, {hours} часов")
        except Exception as e:
            logger.error(f"Ошибка в pts_command: {e}")
            await ctx.send(f"{ctx.author.name}: Ошибка при получении данных")

    @commands.command(name="map", aliases=["мап"])
    async def map_command(self, ctx):
        args = ctx.message.content.split()[1:] if len(ctx.message.content.split()) > 1 else []
        nickname = " ".join(args) if args else "BOSasha"
        
        try:
            servers_resp = requests.get('https://master1.ddnet.tw/ddnet/15/servers.json', timeout=5)
            servers_data = servers_resp.json()
            
            player_info = None
            for server in servers_data.get('servers', []):
                for client in server.get('info', {}).get('clients', []):
                    if client.get('name') == nickname:
                        player_info = {
                            'serverName': server.get('info', {}).get('name'),
                            'mapName': server.get('info', {}).get('map', {}).get('name'),
                            'ip': server.get('addresses', [None])[0]
                        }
                        break
                if player_info:
                    break
            
            if not player_info:
                await ctx.send(f"{ctx.author.name}: Игрок {nickname} не найден на серверах.")
                return

            map_url = f"https://ddnet.org/maps/?json={quote(player_info['mapName'])}"
            map_data = requests.get(map_url, timeout=5).json()
            
            ip_clean = player_info['ip'].replace("tw-0.6+udp://", "") if player_info['ip'] else "—"
            stars = '★' * map_data.get('difficulty', 0)
            
            msg = (
                f"Карта: {map_data.get('name', '—')}. "
                f"Поинты: {map_data.get('points', '—')}. "
                f"Тип: {map_data.get('type', '—')}. "
                f"Сложность: {stars}. "
                f"IP: {ip_clean}. "
                f"Сервер: {player_info['serverName']}"
            )
            await ctx.send(msg)
        except Exception as e:
            logger.error(f"Ошибка в map_command: {e}")
            await ctx.send(f"{ctx.author.name}: Ошибка при получении данных")

    @commands.command(name="rank", aliases=["ранк"])
    async def rank_command(self, ctx):
        args_str = ctx.message.content[len(ctx.command.name) + 1:].strip()

        if not args_str:
            await ctx.send("❌ Укажи название карты! Формат: !rank [ник], <название карты>")
            return
        
        if ',' in args_str:
            parts = args_str.split(',', 1)
            player = parts[0].strip()
            map_name = parts[1].strip()
        else:
            player = "BOSasha"
            map_name = args_str.strip()
        
        if not map_name:
            await ctx.send("❌ Не указана карта! Формат: !rank [ник], <название карты>")
            return
        
        try:
            data = await self.get_ddstats_data(player)
            if not data:
                await ctx.send(f"🚫 Игрок {player} не найден")
                return
            
            normalized_map_name = self.normalize_map_name(map_name)
            found_finished = False
            result = {}
            
            for record in data.get("finishes", []):
                map_data = record.get("map", {})
                current_map_name = map_data.get("map", "")
                
                if self.normalize_map_name(current_map_name) == normalized_map_name:
                    found_finished = True
                    result = {
                        "time": record.get("time", 0),
                        "rank": record.get("rank", "N/A"),
                        "team_rank": record.get("team_rank", "N/A")
                    }
                    break
            
            if not found_finished:
                for record in data.get("unfinished_maps", []):
                    map_data = record.get("map", {})
                    current_map_name = map_data.get("map", "")
                    
                    if self.normalize_map_name(current_map_name) == normalized_map_name:
                        await ctx.send(f"ℹ️ Игрок {player} не финишировал карту '{map_name}'")
                        return
                
                await ctx.send(f"🚫 Карта '{map_name}' не найдена в записях {player}")
                return
            
            time_seconds = result["time"]
            minutes = time_seconds / 60
            time_str = f"{minutes:.2f}" if minutes >= 1 else f"{time_seconds:.2f} сек"
            
            response_msg = (
                f"{player} прошёл карту {map_name}\n"
                f" за: {time_str}\n, "
                f"Rank: #{result['rank']}\n,"
                f" Team Rank: #{result['team_rank'] if result['team_rank'] != 'N/A' else 'N/A'}"
            )
            await ctx.send(response_msg)
            
        except Exception as e:
            logger.error(f"Ошибка в rank_command: {e}")
            await ctx.send(f"⚠️ Ошибка: {str(e)}")

    async def event_raw_usernotice(self, channel, tags):
        msg_id = tags.get("msg-id")
        user = tags.get("display-name", "Кто-то")

        if msg_id == "raid":
            raider = tags.get("msg-param-displayName", user)
            viewers = tags.get("msg-param-viewerCount", "много")
            msg = f"🎉 Рейд от {raider}! Добро пожаловать {viewers} зрителям! Наши соцсети: !links / !ссылки ♥"
            logger.info(f"Рейд: {raider} ({viewers} зрителей)")
            await channel.send(msg)

        elif msg_id == "sub":
            msg = f"{user} оформил(а) подписку! Спасибо за поддержку! 🙏"
            logger.info(f"Подписка: {user}")
            await channel.send(msg)

        elif msg_id == "resub":
            months = tags.get("msg-param-cumulative-months", "?")
            msg = f"{user} уже {months} месяцев с нами! Спасибо за поддержку! ❤️"
            logger.info(f"Продление подписки: {user}, {months} месяцев")
            await channel.send(msg)

        elif msg_id == "subgift":
            recipient = tags.get("msg-param-recipient-display-name", "друг")
            gifter = user
            msg = f"{gifter} подарил(а) подписку {recipient}! Спасибо за поддержку! ❤️"
            logger.info(f"Подарочная подписка: {gifter} -> {recipient}")
            await channel.send(msg)

if __name__ == "__main__":
    bot = TwitchBot()
    bot.run()