import threading
import time
import asyncio
import os
from bots.discord1.bot import bot as discord_bot_instance
from bots.twitch.bot1.core import TwitchBot as TwitchBot1
from bots.twitch.bot23.core import TwitchBot as TwitchBot2
from bots.telegram1.bot import main as telegram_main
from utils import setup_logger

logger = setup_logger("MainApp")
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")


def run_discord():
    logger.info("Запуск Discord бота...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(discord_bot_instance.start(DISCORD_TOKEN))
    loop.close()


def run_twitch(bot_class):
    logger.info(f"Запуск Twitch бота {bot_class.__name__}...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    bot = bot_class()
    loop.run_until_complete(bot.start())


def main():
    logger.info("Запуск основного приложения...")

    # Запускаем Discord в отдельном потоке
    threading.Thread(target=run_discord, daemon=True).start()

    # Запускаем Twitch ботов (каждого в отдельном потоке)
    threading.Thread(target=run_twitch, args=(TwitchBot1,), daemon=True).start()
    threading.Thread(target=run_twitch, args=(TwitchBot2,), daemon=True).start()

    # Запускаем Telegram бота в основном потоке
    telegram_main(discord_bot_instance)

    # Чтобы скрипт не завершался
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Завершение программы")


if __name__ == "__main__":
    main()
