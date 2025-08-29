import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from utils import setup_logger

# Загрузка переменных окружения
load_dotenv()

# Настройка логгера
logger = setup_logger("Discordbot")

# Установка интентов
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True

# Создание объекта бота
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Импорт команд и событий 
from bots.discord1 import events, commands as bot_commands

# Импорт и запуск очереди слушателя 
from bots.discord1.queue_listener import setup_queue_listener
setup_queue_listener(bot)
