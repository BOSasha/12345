import asyncio
from discord.ext import tasks
from discord import TextChannel
from core.message_bus import discord_message_queue
from bots.discord1.utils import logger

TARGET_CHANNEL_ID = 1277676824973017172  # ID канала

def setup_queue_listener(bot):
    @tasks.loop(seconds=1)
    async def listen_and_forward():
        if not bot.is_ready():
            return

        try:
            msg = discord_message_queue.get_nowait()
        except asyncio.QueueEmpty:
            return

        channel = bot.get_channel(TARGET_CHANNEL_ID)
        if isinstance(channel, TextChannel):
            await channel.send(msg)

    async def on_ready_listener():
        if not listen_and_forward.is_running():
            listen_and_forward.start()
            logger.info("Очередь сообщений Discord запущена.")

    bot.add_listener(on_ready_listener, "on_ready")
