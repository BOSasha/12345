import os
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from bots.telegram1.handlers import (
    help_command, choose_command, roll_command,
    coin_command, ball8_command, stat_command, map_command,
    setup_stream_notify_job, setup_discord_bot,
    handle_message
)
from utils import setup_logger

logger = setup_logger("TelegramBot")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

def main(discord_bot=None): 
    logger.info("Запуск Telegram main()...")

    if discord_bot:
        logger.info("Передан Discord бот в Telegram")
        setup_discord_bot(discord_bot) 

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("choose", choose_command))
    app.add_handler(CommandHandler("roll", roll_command))
    app.add_handler(CommandHandler("coin", coin_command))
    app.add_handler(CommandHandler("8ball", ball8_command))
    app.add_handler(CommandHandler("stat", stat_command))
    app.add_handler(CommandHandler("map", map_command))
    app.add_handler(MessageHandler(filters.ALL, handle_message))
    setup_stream_notify_job(app) 

    app.run_polling()
