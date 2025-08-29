import asyncio

# Глобальная очередь для взаимодействия Telegram → Discord
discord_message_queue = asyncio.Queue()