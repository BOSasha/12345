# --- Twitch уведомления и вспомогательные функции для Discord-бота ---
import aiohttp
import os
import discord
from discord.ext import tasks
from bots.discord1.bot import bot
from discord.ext import tasks

TWITCH_CLIENT_ID = os.getenv('TWITCH_CLIENT_ID')
TWITCH_CLIENT_SECRET = os.getenv('TWITCH_CLIENT_SECRET')
TWITCH_CHANNEL = 'shenfrush'
NOTIFY_CHANNEL_ID = 1301387969994952745
twitch_access_token = None
is_streaming = False
stream_notification_message = None

async def get_twitch_token():
    global twitch_access_token
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": TWITCH_CLIENT_ID,
        "client_secret": TWITCH_CLIENT_SECRET,
        "grant_type": "client_credentials"
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, params=params) as resp:
            data = await resp.json()
            twitch_access_token = data.get("access_token")

async def check_stream_status():
    global is_streaming, twitch_access_token, stream_notification_message
    if not twitch_access_token:
        await get_twitch_token()
    url = f"https://api.twitch.tv/helix/streams?user_login={TWITCH_CHANNEL}"
    headers = {
        'Client-ID': TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {twitch_access_token}'
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            data = await response.json()
            if 'data' in data and data['data']:
                stream_info = data['data'][0]
                viewer_count = stream_info.get('viewer_count', 0)
                title = stream_info.get('title', 'Без названия')
                game_name = "Не указана"
                game_id = stream_info.get("game_id")
                if game_id:
                    async with session.get(f"https://api.twitch.tv/helix/games?id={game_id}", headers=headers) as game_resp:
                        game_data = await game_resp.json()
                        if game_data.get("data"):
                            game_name = game_data["data"][0]["name"]
                if not is_streaming:
                    is_streaming = True
                    await send_or_edit_stream_notification(viewer_count, title, game_name)
                else:
                    await send_or_edit_stream_notification(viewer_count, title, game_name)
            else:
                if is_streaming:
                    is_streaming = False
                    stream_notification_message = None

async def send_or_edit_stream_notification(viewer_count, title, game_name):
    global stream_notification_message
    channel = bot.get_channel(NOTIFY_CHANNEL_ID)
    stream_url = f"https://www.twitch.tv/{TWITCH_CHANNEL}"
    embed = discord.Embed(
        title="🎮 Стрим начался!",
        description=f"**Игра:** {game_name}\n**Зрителей:** {viewer_count}\n**Название:** {title}",
        color=discord.Color.blue())
    embed.add_field(name="💥 Ссылка на стрим", value=f"[Перейти]({stream_url})", inline=False)
    embed.set_footer(text="by BOSasha • Shenята | TWITCH")
    if channel:
        if stream_notification_message is None:
            stream_notification_message = await channel.send("@everyone Шен запустил стрим!", embed=embed)
        else:
            await stream_notification_message.edit(embed=embed)

@tasks.loop(minutes=1)
async def auto_notify_stream():
    await check_stream_status()
# --- Вспомогательные переменные и функции для Discord-бота ---
import discord
from discord.ext import commands
from datetime import datetime
from utils import setup_logger
import json
import os

logger = setup_logger("DiscordBot")

LEVEL_ROLES = {
    10: '🟥 Паралелепипед',
    15: '👾 Полупок',
    20: '✨ VIP',
}
GIF_WELCOME_URL = 'https://media.discordapp.net/attachments/685815150376255502/1282276742664425504/TIIINzVMap8.gif'
GIF_GOODBYE_URL = 'https://media.discordapp.net/attachments/937113595219693588/1333162715853623406/ezgif-2-bb540f2ee7.gif'

def get_user_data(user_id, users_collection=None):
    if users_collection is None:
        raise ValueError("users_collection must be provided!")
    logger.debug(f"Получение данных пользователя {user_id}")
    user = users_collection.find_one({"_id": str(user_id)})
    if not user:
        logger.info(f"Создаю нового пользователя в базе: {user_id}")
        user = {
            "_id": str(user_id),
            "xp": 0,
            "level": 0,
            "last_message_day": str(datetime.today().date())
        }
        users_collection.insert_one(user)
    return user

def update_user_data(user_id, data, users_collection=None):
    if users_collection is None:
        raise ValueError("users_collection must be provided!")
    result = users_collection.update_one({"_id": str(user_id)}, {"$set": data}, upsert=True)
    logger.debug(f"Обновлено документов: {result.modified_count}, апсертов: {result.upserted_id}")

def has_moderator_role(MODERATOR_ROLE_NAME):
    async def predicate(ctx):
        role = discord.utils.get(ctx.author.roles, name=MODERATOR_ROLE_NAME)
        if role is None:
            await ctx.send("🚫 У тебя нет прав модератора для этой команды!")
            return False
        return True
    return commands.check(predicate)

def has_required_role(REQUIRED_ROLE_NAME):
    async def predicate(ctx):
        role = discord.utils.get(ctx.author.roles, name=REQUIRED_ROLE_NAME)
        if role is None:
            await ctx.send("🚫 У тебя нет прав на выполнение этой команды!")
            return False
        return True
    return commands.check(predicate)

def xp_for_next_level(level):
    return (level * 100) + 200
# === MongoDB ===
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    logger.error("Не указан MONGO_URI в .env файле!")
    raise RuntimeError("MONGO_URI отсутствует в .env")

client = MongoClient(MONGO_URI)
db = client["shenbot"]
users_collection = db["users"]

