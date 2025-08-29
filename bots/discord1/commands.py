
# --- Команды Discord-бота ---
import discord
from discord.ext import commands
import urllib.parse
import aiohttp
from datetime import datetime, timedelta
from bots.discord1.utils import LEVEL_ROLES, GIF_WELCOME_URL, GIF_GOODBYE_URL, get_user_data, update_user_data, has_moderator_role, has_required_role, xp_for_next_level, logger
from .bot import bot
import os
from pymongo import MongoClient

# Константы и переменные для Discord-бота
LOG_CHANNEL_ID = 1392463222103212144
WELCOME_CHANNEL_ID = 1280071795986403393
COMMANDS_CHANNEL_ID = 1290295233300402227
MODERATOR_ROLE_NAME = '🛡 Модератор'
REQUIRED_ROLE_NAME = '✭'

# MongoDB
mongo_uri = os.getenv('MONGO_URI')
mongo_client = MongoClient(mongo_uri, tls=True, tlsAllowInvalidCertificates=True)
db = mongo_client["shenbot"]
users_collection = db["users"]

import json
import random
with open("fairytales.json", "r", encoding="utf-8") as f:
    fairy_tales = json.load(f)

@bot.command(name='модер')
@commands.has_role(REQUIRED_ROLE_NAME)
@commands.has_permissions(manage_roles=True)
async def moder(ctx):
    if not ctx.message.mentions:
        await ctx.send('⚠️ Пожалуйста, укажи пользователя через @упоминание.')
        return
    member = ctx.message.mentions[0]
    role = discord.utils.get(ctx.guild.roles, name=MODERATOR_ROLE_NAME)
    if role is None:
        await ctx.send(f'❌ Роль "{MODERATOR_ROLE_NAME}" не найдена.')
        return
    try:
        await member.add_roles(role, reason=f'Выдана роль модера по команде {ctx.author}')
        log_channel = bot.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            embed_log = discord.Embed(
                title="✅ Роль модератора выдана",
                description=(f"Модератор: {ctx.author.mention}\n"
                             f"Пользователь: {member.mention}\n"
                             f"Дата: {ctx.message.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                , color=discord.Color.green())
            embed_log.set_footer(text="by BOSasha • Shenята | TWITCH")
            await log_channel.send(embed=embed_log)
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed_welcome = discord.Embed(
                title="🚀 Новый модератор на борту!",
                description=(f"🎮 Загрузка модератора: {member.mention}...\n"
                             "✅ Рады видеть тебя в Shenята | TWITCH!\n"
                             "🛡️ Вперёд, к новым победам и справедливости!"),
                color=discord.Color.blue())
            embed_welcome.set_image(url=GIF_WELCOME_URL)
            embed_welcome.set_thumbnail(url=member.display_avatar.url)
            embed_welcome.set_footer(text="by BOSasha • Shenята | TWITCH")
            await channel.send(embed=embed_welcome)
        else:
            await ctx.send('❌ Канал для приветствия не найден.')
    except discord.Forbidden:
        await ctx.send('❌ У меня нет прав на изменение ролей или отправку сообщений.')
    except Exception as e:
        await ctx.send(f"⚠️ Ошибка: {e}")
        logger.exception(f"Ошибка при выдаче модера: {e}")

@bot.command(name='снять')
@commands.has_role(REQUIRED_ROLE_NAME)
@commands.has_permissions(manage_roles=True)
async def remove_mod(ctx):
    if not ctx.message.mentions:
        await ctx.send('⚠️ Пожалуйста, укажи пользователя через @упоминание.')
        return
    member = ctx.message.mentions[0]
    role = discord.utils.get(ctx.guild.roles, name=MODERATOR_ROLE_NAME)
    if role is None:
        await ctx.send(f'❌ Роль "{MODERATOR_ROLE_NAME}" не найдена.')
        return
    try:
        await member.remove_roles(role, reason=f'Снятие роли модера по команде {ctx.author}')
        log_channel = bot.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            embed_log = discord.Embed(
                title="❌ Роль модератора снята",
                description=(f"Модератор: {ctx.author.mention}\n"
                             f"Пользователь: {member.mention}\n"
                             f"Дата: {ctx.message.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                , color=discord.Color.red())
            embed_log.set_footer(text="by BOSasha • Shenята | TWITCH")
            await log_channel.send(embed=embed_log)
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed_goodbye = discord.Embed(
                title="👋 Модератор покидает пост",
                description=(f"🎮 Снятие роли модератора: {member.mention}...\n"
                             "✅ Спасибо за твою работу в Shenята | TWITCH!\n"
                             "🛡️ Удачи и новых достижений!"),
                color=discord.Color.red())
            embed_goodbye.set_image(url=GIF_GOODBYE_URL)
            embed_goodbye.set_thumbnail(url=member.display_avatar.url)
            embed_goodbye.set_footer(text="by BOSasha • Shenята | TWITCH")
            await channel.send(embed=embed_goodbye)
        else:
            await ctx.send('❌ Канал для прощания не найден.')
    except discord.Forbidden:
        await ctx.send('❌ У меня нет прав на изменение ролей.')
    except Exception as e:
        await ctx.send(f"⚠️ Ошибка: {e}")
        logger.exception(f"Ошибка при снятии модера: {e}")

@bot.command(name='ранг')
async def rank(ctx, member: discord.Member = None):
    if not discord.utils.get(ctx.author.roles, name=REQUIRED_ROLE_NAME) and ctx.channel.id != COMMANDS_CHANNEL_ID:
        await ctx.message.delete()
        msg = await ctx.send(f"⚠️ Используй эту команду только в канале <#{COMMANDS_CHANNEL_ID}>.")
        await msg.delete(delay=3)
        return
    if not member:
        member = ctx.author
    user_data = get_user_data(str(member.id), users_collection)
    level = user_data.get("level", 0)
    xp = user_data.get("xp", 0)
    next_level_xp = (level * 100) + 200
    xp_needed = max(0, next_level_xp - xp)
    embed = discord.Embed(title=f"Карточка игрока: {member.display_name}", color=discord.Color.blue())
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Уровень", value=str(level), inline=True)
    embed.add_field(name="XP", value=f"{xp} / {next_level_xp}", inline=True)
    embed.add_field(name="До следующего уровня", value=f"{xp_needed} XP", inline=False)
    embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=ctx.guild.icon.url if ctx.guild.icon else discord.Embed.Empty)
    await ctx.send(embed=embed)
    logger.info(f"Команда !ранг успешно выполнена пользователем {ctx.author}")

@bot.command(name='топ')
async def top(ctx):
    if not discord.utils.get(ctx.author.roles, name=REQUIRED_ROLE_NAME) and ctx.channel.id != COMMANDS_CHANNEL_ID:
        await ctx.message.delete()
        msg = await ctx.send(f"⚠️ Используй эту команду только в канале <#{COMMANDS_CHANNEL_ID}>.")
        await msg.delete(delay=3)
        return
    top_users = list(users_collection.find().sort([("level", -1), ("xp", -1)]).limit(10))
    if not top_users:
        await ctx.send("Пока никто не набрал XP.")
        return
    embed = discord.Embed(title="🔥 Топ 10 по уровню", color=discord.Color.blue())
    for i, user_data in enumerate(top_users):
        member = ctx.guild.get_member(int(user_data["_id"]))
        name = member.display_name if member else f"Пользователь {user_data['_id']}"
        level = user_data.get("level", 0)
        xp = user_data.get("xp", 0)
        next_level_xp = (level * 100) + 200
        embed.add_field(name=f"{i + 1}. {name}", value=f"Уровень: **{level}**\nXP: **{xp}** / {next_level_xp}", inline=False)
    embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=ctx.guild.icon.url if ctx.guild.icon else discord.Embed.Empty)
    await ctx.send(embed=embed)
    logger.info(f"Команда !топ успешно выполнена пользователем {ctx.author}")

@bot.command(name='установить')
@commands.has_role(REQUIRED_ROLE_NAME)
@commands.has_permissions(manage_roles=True)
async def set_level(ctx, member: discord.Member, level: int):
    user_id = str(member.id)
    user_data = get_user_data(user_id, users_collection)
    old_level = user_data.get("level", 0)
    user_data["level"] = level
    user_data["xp"] = 0
    total_xp = 0
    for lvl in range(level):
        total_xp += (lvl * 100) + 200
    user_data["total_xp"] = total_xp
    update_user_data(user_id, user_data, users_collection)
    for lvl, role_name in LEVEL_ROLES.items():
        role = discord.utils.get(ctx.guild.roles, name=role_name)
        if role and role in member.roles:
            await member.remove_roles(role)
    give_role_name = None
    for lvl, role_name in sorted(LEVEL_ROLES.items()):
        if level >= lvl:
            give_role_name = role_name
        else:
            break
    if give_role_name:
        role = discord.utils.get(ctx.guild.roles, name=give_role_name)
        if role and role not in member.roles:
            await member.add_roles(role)
    await ctx.send(f"✅ Уровень пользователя {member.mention} изменён с {old_level} на {level}.")
    logger.info(f"Уровень пользователя {member} изменён с {old_level} на {level} по команде {ctx.author}")
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel:
        embed = discord.Embed(
            title="⚙️ Уровень установлен вручную",
            description=(f"Модератор: {ctx.author.mention}\n"
                         f"Пользователь: {member.mention}\n"
                         f"Старый уровень: {old_level}\n"
                         f"Новый уровень: {level}\n"
                         f"Дата: {ctx.message.created_at.strftime('%Y-%m-%d %H:%M:%S')}"),
            color=discord.Color.orange())
        embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=ctx.guild.icon.url if ctx.guild.icon else discord.Embed.Empty)
        await log_channel.send(embed=embed)

@bot.command(name='сказка')
async def fairytale(ctx):
    tale = random.choice(fairy_tales)
    await ctx.send(f"📖 {tale}")


@bot.command(name='помощь')
async def help_command(ctx):
    embed = discord.Embed(
        title="🧊 BotFRusH | Команды помощи",
        description=(
            "Вот список доступных команд:\n"
            "\n"
            "🔹 **Рейтинг:**\n"
            "`!ранг` — твой уровень и XP\n"
            "`!топ` — топ 10 по активности\n"
            "\n"
            "🎮 **Развлечения:**\n"
            "`!сказка` — расскажет тебе казку на ночь\n"
            "\n"
            "🌐 **DDnet команды:**\n"
            "`!стат <ник>` — получить статистику игрока\n"
        ),
        color=discord.Color.blue()
    )
    # Добавляем иконку сервера в футер, если есть
    server_icon = ctx.guild.icon.url if ctx.guild and ctx.guild.icon else None
    embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=server_icon)
    await ctx.send(embed=embed)
    logger.info(f"Команда !помощь успешно выполнена пользователем {ctx.author}")

FLAGS = {"RUS": "🇷🇺", "GER": "🇩🇪", "POL": "🇵🇱", "USA": "🇺🇸", "KOR": "🇰🇷", "BRA": "🇧🇷", "CHN": "🇨🇳", "JPN": "🇯🇵", "FRA": "🇫🇷", "ESP": "🇪🇸", "UKR": "🇺🇦", "CAN": "🇨🇦", "ITA": "🇮🇹", "GBR": "🇬🇧"}

@bot.command(name='стат')
async def stat(ctx, *, player_name: str = None):
    if player_name is None:
        await ctx.send("❌ Пожалуйста, укажи имя игрока. Использование: `!стат <имя>`")
        return
    has_star = discord.utils.get(ctx.author.roles, name=REQUIRED_ROLE_NAME)
    if not has_star and ctx.channel.id != COMMANDS_CHANNEL_ID:
        await ctx.message.delete()
        msg = await ctx.send(f"⚠️ Используй эту команду только в канале <#{COMMANDS_CHANNEL_ID}>.")
        await msg.delete(delay=3)
        return
    player_name_encoded = urllib.parse.quote(player_name)
    url = f"https://ddnet.org/players/?json2={player_name_encoded}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Referer': 'https://ddnet.org/players/', 'Accept': 'application/json'}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            if resp.status != 200:
                await ctx.send(f"❌ Не удалось получить данные для {player_name}.")
                return
            data = await resp.json(content_type=None)
            if not data:
                await ctx.send(f"❌ Нет данных для {player_name}.")
                return
            points = data.get('points', {})
            rank = data.get('rank', {})
            team_rank = data.get('team_rank', {})
            first_finish = data.get('first_finish', {})
            favorite_server = data.get('favorite_server', {}).get('server', '—')
            favorite_partners = data.get('favorite_partners', [])
            hours_year = data.get('hours_played_past_365_days', 0)
            flag_player = FLAGS.get(favorite_server, "🌐")
            if favorite_partners:
                partner_name = favorite_partners[0].get('name', '—')
                partner_finishes = favorite_partners[0].get('finishes', 0)
                partner_flag = FLAGS.get(favorite_server, "🌐")
                favorite_partner = f"{partner_flag} {partner_name} — {partner_finishes} финишей"
            else:
                favorite_partner = "—"
            if first_finish:
                ts = first_finish.get('timestamp')
                if ts:
                    first_finish_date = datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d')
                else:
                    first_finish_date = "—"
            else:
                first_finish_date = "—"
            embed = discord.Embed(title=f"{flag_player} **{player_name}**", color=discord.Color.blue())
            embed.add_field(name="👥 Любимый партнёр:", value=favorite_partner, inline=False)
            embed.add_field(name="🏆 Поинты:", value=f"{points.get('points', '—')} — #{points.get('rank', '—')}", inline=False)
            embed.add_field(name="🎯 Rank:", value=f"{rank.get('points', '—')} — #{rank.get('rank', '—')}", inline=False)
            embed.add_field(name="👑 Team rank:", value=f"{team_rank.get('points', '—')} — #{team_rank.get('rank', '—')}", inline=False)
            embed.add_field(name="🕒 Часы за год:", value=f"{round(hours_year, 1)} ч" if hours_year else "—", inline=False)
            embed.add_field(name="🚀 Первый финиш:", value=f"{first_finish_date}", inline=False)
            embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=ctx.guild.icon.url if ctx.guild and ctx.guild.icon else None)
            await ctx.send(embed=embed)

HOT_CHANNEL_ID = 1277679142128713780
@bot.command(name='хот')
@commands.has_role(REQUIRED_ROLE_NAME)
async def hot(ctx, *, message_text=None):
    hot_channel = ctx.guild.get_channel(HOT_CHANNEL_ID)
    if hot_channel is None:
        await ctx.send("❗ Канал для горячих сообщений не найден.")
        return
    if message_text is None and len(ctx.message.attachments) == 0:
        await ctx.send("❗ Напиши сообщение и/или прикрепи фото.")
        return
    embed = discord.Embed(description=message_text or "", color=discord.Color.blue())
    if ctx.message.attachments:
        attachment = ctx.message.attachments[0]
        if attachment.content_type and attachment.content_type.startswith("image"):
            embed.set_image(url=attachment.url)
    embed.set_footer(text="by BOSasha • Shenята | TWITCH", icon_url=ctx.guild.icon.url if ctx.guild.icon else None)
    await hot_channel.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        logger.warning(f"CheckFailure: {error}")
        return
    if isinstance(error, commands.CommandNotFound):
        logger.warning(f"CommandNotFound: {error}")
        return
    logger.error(f"Ошибка выполнения команды: {error}")
