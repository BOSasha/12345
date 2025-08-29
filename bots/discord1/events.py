# --- События Discord-бота ---
import random
import discord
import time
from collections import defaultdict
import asyncio
from bots.discord1.utils import (
    logger,
    get_twitch_token,
    auto_notify_stream,
    get_user_data,
    users_collection
)
from bots.discord1.bot import bot

MEME_EMOJIS = ["😂", "🤣", "🔥", "👍", "💀", "🤡", "🥶", "😎", "✨", "🥵"]

# Хранение времени последнего сообщения для cooldown
last_message_time = defaultdict(lambda: 0)

@bot.event
async def on_ready():
    logger.info(f'Бот {bot.user} подключён к Discord!')

    logger.info("Запрашиваю токен Twitch...")
    await get_twitch_token()
    logger.info("Токен Twitch получен.")

    try:
        auto_notify_stream.start()
        logger.info("Цикл автоуведомлений о стриме запущен.")
    except RuntimeError:
        logger.warning("Цикл автоуведомлений уже запущен, пропускаю.")

    logger.info("Ставлю активность бота...")
    activity = discord.Activity(type=discord.ActivityType.watching, name="стрим ShenFRusH")
    await bot.change_presence(activity=activity)
    logger.info("Активность установлена.")

def add_xp_advanced(user_id: str, message: discord.Message, collection, base_xp=2, max_xp=10, cooldown=15):
    now = time.time()
    last_time = last_message_time[user_id]

    if now - last_time < cooldown:
        logger.debug(f"XP не начислен {user_id} — сообщение слишком рано ({now - last_time:.1f} сек)")
        return False, None

    last_message_time[user_id] = now

    message_length = len(message.content)
    bonus_xp = message_length // 10  # каждые 10 символов = 1 доп. XP
    total_xp = min(base_xp + bonus_xp, max_xp)

    user = get_user_data(user_id, collection)
    new_xp = user["xp"] + total_xp
    level = user["level"]
    xp_needed = (level * 100) + 200
    leveled_up = False

    if new_xp >= xp_needed:
        level += 1
        new_xp -= xp_needed
        leveled_up = True

    collection.update_one(
        {"_id": user_id},
        {"$set": {"xp": new_xp, "level": level}}
    )

    logger.info(f"Начислено {total_xp} XP пользователю {user_id}. Уровень: {level}, XP: {new_xp}/{xp_needed}")
    return leveled_up, level

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    if message.attachments:
        # Выбираем случайный эмодзи
        emoji = random.choice(MEME_EMOJIS)
        await message.add_reaction(emoji)

    user_id = str(message.author.id)
    leveled_up, level = add_xp_advanced(user_id, message, users_collection)

    if leveled_up:
        try:
            await message.channel.send(
                f"🎉 {message.author.mention}, ты поднялся на **{level} уровень**!"
            )
        except discord.Forbidden:
            logger.warning(f"Не удалось отправить сообщение о повышении уровня для {user_id}")
        except Exception as e:
            logger.error(f"Произошла ошибка при отправке сообщения: {str(e)}")

    # Важно: этот вызов должен быть внутри on_message, но вне блока if leveled_up
    await bot.process_commands(message)