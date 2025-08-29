
import os
import sys
from telegram.error import TelegramError
from core.message_bus import discord_message_queue

# --- Настройки для автоуведомления о стриме ---
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")
TWITCH_CHANNEL = "shenfrush"
CHAT_ID = -1002371542183
MESSAGE_THREAD_ID = 3
TARGET_THREAD_ID = 24
CHECK_INTERVAL_SECONDS = 60

discord_bot = None

def setup_discord_bot(bot_instance):
    global discord_bot
    discord_bot = bot_instance

# --- Глобальные переменные для стрима ---
twitch_access_token = None
is_streaming = False
last_message_id = None
last_title = None
last_game_name = None
last_viewer_count = None


async def get_twitch_token():
    """Получаем новый токен Twitch API"""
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


async def check_stream_status(context):
    """Проверка статуса стрима и обновление сообщения"""
    global is_streaming, twitch_access_token, last_message_id, last_title, last_game_name, last_viewer_count

    bot = context.bot

    if not twitch_access_token:
        await get_twitch_token()
    if not twitch_access_token:
        return

    url = f"https://api.twitch.tv/helix/streams?user_login={TWITCH_CHANNEL}"
    headers = {
        'Client-ID': TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {twitch_access_token}'
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                data = await response.json()

                if 'data' in data and data['data']:
                    # Стрим идёт
                    stream_info = data['data'][0]
                    viewer_count = stream_info.get('viewer_count', 0)
                    title = stream_info.get('title', 'Без названия')

                    # Получаем название игры
                    game_name = "Не указана"
                    game_id = stream_info.get("game_id")
                    if game_id:
                        async with session.get(f"https://api.twitch.tv/helix/games?id={game_id}", headers=headers) as game_resp:
                            game_data = await game_resp.json()
                            if game_data.get("data"):
                                game_name = game_data["data"][0]["name"]

                    stream_url = f"https://www.twitch.tv/{TWITCH_CHANNEL}"

                    # Добавляем время обновления, чтобы Telegram не кешировал
                    updated_time = datetime.now().strftime('%H:%M:%S')

                    text = (
                        "🎮 <b>Стрим начался!</b>\n\n"
                        f"👾 <b>Игра:</b> {game_name}\n"
                        f"👥 <b>Зрителей:</b> {viewer_count}\n"
                        f"📄 <b>Название:</b> {title}\n"
                        f"🕒 Обновлено: {updated_time}\n\n"
                        f"💥 <a href='{stream_url}'>Перейти на стрим</a>"
                    )

                    # Если стрим только начался — отправляем новое сообщение
                    if not is_streaming:
                        is_streaming = True
                        try:
                            sent = await bot.send_message(
                                chat_id=CHAT_ID,
                                text=text,
                                parse_mode=ParseMode.HTML,
                                disable_web_page_preview=False,
                                message_thread_id=MESSAGE_THREAD_ID
                            )
                            last_message_id = sent.message_id
                        except TelegramError:
                            pass
                        last_title = title
                        last_game_name = game_name
                        last_viewer_count = viewer_count
                    else:
                        # Обновляем сообщение всегда, а не только при изменениях
                        if last_message_id:
                            try:
                                await bot.edit_message_text(
                                    chat_id=CHAT_ID,
                                    message_id=last_message_id,
                                    text=text,
                                    parse_mode=ParseMode.HTML,
                                    disable_web_page_preview=False
                                )
                            except TelegramError:
                                pass
                        last_title = title
                        last_game_name = game_name
                        last_viewer_count = viewer_count

                else:
                    # Стрим завершён
                    if is_streaming:
                        is_streaming = False
                        if last_message_id:
                            try:
                                await bot.edit_message_text(
                                    chat_id=CHAT_ID,
                                    message_id=last_message_id,
                                    text="❌ Стрим завершён.",
                                    parse_mode=ParseMode.HTML
                                )
                            except TelegramError:
                                pass
                        last_message_id = None
                        last_title = None
                        last_game_name = None
                        last_viewer_count = None

    except Exception:
        pass


def setup_stream_notify_job(application):
    """Запускаем периодическую проверку через job_queue"""
    application.job_queue.run_repeating(
        check_stream_status,
        interval=CHECK_INTERVAL_SECONDS,
        first=5
    )
# --- Хендлеры и команды Telegram-бота ---
import os
import asyncio
import aiohttp
import urllib.parse
import random
from datetime import datetime
from telegram import Update, Bot
from telegram.constants import ParseMode
from telegram.ext import CommandHandler, ContextTypes
from utils import setup_logger

logger = setup_logger("TelegramBot")

FLAGS = {
    "RUS": "🇷🇺",
    "GER": "🇩🇪",
    "POL": "🇵🇱",
    "USA": "🇺🇸",
    "KOR": "🇰🇷",
    "BRA": "🇧🇷",
    "CHN": "🇨🇳",
    "JPN": "🇯🇵",
    "FRA": "🇫🇷",
    "ESP": "🇪🇸",
    "UKR": "🇺🇦",
    "CAN": "🇨🇦",
    "ITA": "🇮🇹",
    "GBR": "🇬🇧",
}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user
    message = update.message
    thread_id = getattr(message, "message_thread_id", None)

    if chat_id != CHAT_ID:
        return

    if thread_id != TARGET_THREAD_ID:
        return

    member = await context.bot.get_chat_member(chat_id, user.id)
    if member.status not in ("administrator", "creator"):
        return

    msg = ""

    if message.text:
        msg = message.text
    
    elif message.photo:
        photo = message.photo[-1]
        file = await context.bot.get_file(photo.file_id)
        msg = f"[Фото]({file.file_path})"

    elif message.video:
        video = message.video
        file = await context.bot.get_file(video.file_id)
        msg = f"[Видео]({file.file_path})"

    else:
        msg = "<неподдерживаемое сообщение>"

    await discord_message_queue.put(msg)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /help от {user.id} ({user.first_name})")
    commands = [
        "/stat <code>ник</code> - Статистика игрока DDNet",
        "/map <code>ник</code> - Узнать, на какой карте сейчас игрок DDNet",
        "/choose вариант1 вариант2 ... - Выбрать случайный вариант",
        "/roll - Кинуть кубик (1-100)",
        "/coin - Орёл или решка",
        "/8ball - Магический шар"
    ]
    help_text = "📜 <b>Доступные команды:</b>\n" + "\n".join(commands)
    await update.message.reply_text(help_text, parse_mode=ParseMode.HTML)

async def choose_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /choose от {user.id} ({user.first_name}), аргументы: {context.args}")
    if len(context.args) < 2:
        await update.message.reply_text("❌ Использование: /choose вариант1 вариант2 ...")
        return
    choice = random.choice(context.args)
    await update.message.reply_text(f"Я выбираю: <b>{choice}</b>", parse_mode=ParseMode.HTML)

async def roll_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /roll от {user.id} ({user.first_name})")
    number = random.randint(1, 100)
    await update.message.reply_text(f"🎲 Выпало число: <b>{number}</b>", parse_mode=ParseMode.HTML)

async def coin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /coin от {user.id} ({user.first_name})")
    side = random.choice(["Орёл", "Решка"])
    await update.message.reply_text(f"🪙 Выпало: <b>{side}</b>", parse_mode=ParseMode.HTML)

async def ball8_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /8ball от {user.id} ({user.first_name})")
    answers = [
        "Да", "Нет", "Возможно", "Спроси позже", "Определённо", "Не сегодня",
        "Сомневаюсь", "Скоро узнаешь", "Определенно да", "Определённо нет"
    ]
    answer = random.choice(answers)
    await update.message.reply_text(f"🎱 {answer}")

async def map_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /map от {user.id} ({user.first_name}), аргументы: {context.args}")
    nickname = context.args[0] if context.args else "ShenFRusH"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get('https://master1.ddnet.tw/ddnet/15/servers.json', timeout=5) as resp:
                servers_data = await resp.json()
            logger.debug(f"Данные серверов получены: {servers_data}")
            player_info = None
            for server in servers_data.get('servers', []):
                clients = server.get('info', {}).get('clients', [])
                for client in clients:
                    if client.get('name') == nickname:
                        player_info = {
                            'serverName': server.get('info', {}).get('name'),
                            'mapName': server.get('info', {}).get('map', {}).get('name'),
                            'ip': server.get('addresses', [None])[0],
                            'gameType': server.get('info', {}).get('game_type')
                        }
                        break
                if player_info:
                    break
            if not player_info:
                logger.info(f"Игрок {nickname} не найден на серверах.")
                await update.message.reply_text(f"❌ Игрок <b>{nickname}</b> не найден на серверах.", parse_mode=ParseMode.HTML)
                return
            map_name = player_info.get('mapName')
            if not map_name:
                await update.message.reply_text(f"❌ Не удалось определить карту для <b>{nickname}</b>.", parse_mode=ParseMode.HTML)
                return
            map_url = f"https://ddnet.org/maps/?json={map_name}"
            async with session.get(map_url, timeout=5) as map_resp:
                map_data = await map_resp.json()
            logger.debug(f"Данные карты: {map_data}")
            ip_clean = player_info['ip'].replace("tw-0.6+udp://", "") if player_info['ip'] else "—"
            stars = '★' * map_data.get('difficulty', 0)
            msg = (
                f"🗺️ <b>Карта:</b> <code>{map_data.get('name', '—')}</code>\n"
                f"🏆 <b>Поинты:</b> <b>{map_data.get('points', '—')}</b>\n"
                f"🎮 <b>Тип:</b> <b>{map_data.get('type', '—')}</b>\n"
                f"🌟 <b>Сложность:</b> {stars if stars else '—'}\n"
                f"🌐 <b>IP:</b> <code>{ip_clean}</code>\n"
                f"🖥️ <b>Сервер:</b> <b>{player_info['serverName']}</b>"
            )
            await update.message.reply_text(msg, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.exception(f"Ошибка в /map: {e}")
        await update.message.reply_text(f"⚠️ Ошибка при получении информации: <code>{e}</code>", parse_mode=ParseMode.HTML)

async def stat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Команда /stat от {user.id} ({user.first_name}), аргументы: {context.args}")
    if not context.args:
        await update.message.reply_text("❌ Укажи имя игрока: /stat <имя>")
        return
    player_name = " ".join(context.args).strip()
    player_name_encoded = urllib.parse.quote(player_name)
    url = f"https://ddnet.org/players/?json2={player_name_encoded}"
    headers = {
        'User-Agent': 'Mozilla/5.0',
        'Referer': 'https://ddnet.org/players/',
        'Accept': 'application/json',
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                logger.debug(f"Запрос к DDNet: {url}, статус: {resp.status}")
                if resp.status != 200:
                    await update.message.reply_text(
                        f"❌ Нет данных для <b>{player_name}</b>.",
                        parse_mode=ParseMode.HTML
                    )
                    return
                data = await resp.json(content_type=None)
                logger.debug(f"Ответ DDNet: {data}")
                if not data:
                    await update.message.reply_text(
                        f"❌ Нет данных для <b>{player_name}</b>.",
                        parse_mode=ParseMode.HTML
                    )
                    return
                favorite_partners = data.get('favorite_partners', [])
                teammate_name = favorite_partners[0].get('name', '—') if favorite_partners else "—"
                teammate_finishes = favorite_partners[0].get('finishes', 0) if favorite_partners else 0
                favorite_server = data.get('favorite_server', {}).get('server', '')
                flag = FLAGS.get(favorite_server, "🌐")
                points = data.get('points', {})
                rank = data.get('rank', {})
                team_rank = data.get('team_rank', {})
                hours_year = data.get('hours_played_past_365_days', 0)
                ts = data.get('first_finish', {}).get('timestamp')
                first_finish_date = datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d') if ts else "—"
                text = (
                    f"📊 <b>{flag} {player_name}</b>\n\n"
                    f"👥 <b>Любимый тиммейт:</b> {flag} {teammate_name} — {teammate_finishes} финишей\n"
                    f"🏆 <b>Поинты:</b> {points.get('points', '—')} — #{points.get('rank', '—')}\n"
                    f"🎯 <b>Rank:</b> {rank.get('points', '—')} — #{rank.get('rank', '—')}\n"
                    f"👑 <b>Team rank:</b> {team_rank.get('points', '—')} — #{team_rank.get('rank', '—')}\n"
                    f"🕒 <b>Часы за год:</b> {round(hours_year, 1)} ч\n"
                    f"🚀 <b>Первый финиш:</b> {first_finish_date}"
                )
                await update.message.reply_text(text, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.exception(f"Ошибка в /stat: {e}")
        await update.message.reply_text(
            f"⚠️ Ошибка при получении данных: <code>{e}</code>",
            parse_mode=ParseMode.HTML
        )
