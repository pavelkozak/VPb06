"""
Главный файл приложения - точка входа
Инициализирует бота, загружает настройки из .env и запускает бота
"""
import os
import logging
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv

from database.db_manager import DatabaseManager
from handlers.commands import router

# Загружаем переменные окружения из файла .env
load_dotenv()

# Получаем настройки из переменных окружения
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DB_FILENAME = os.getenv("DB_FILENAME", "tasks.db")  # По умолчанию tasks.db
DEBUG = os.getenv("DEBUG", "false").lower() == "true"  # По умолчанию False

# Создаем директорию для логов, если её нет
log_dir = Path("log")
log_dir.mkdir(exist_ok=True)

# Настраиваем логирование
log_filename = log_dir / f"bot_{datetime.now().strftime('%Y%m%d')}.log"

# Создаем форматтер для логов
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Настраиваем обработчик файла
file_handler = logging.FileHandler(log_filename, encoding='utf-8')
file_handler.setFormatter(formatter)

# Настраиваем основной логгер
logger = logging.getLogger()
logger.setLevel(logging.DEBUG if DEBUG else logging.INFO)
logger.addHandler(file_handler)

# Также выводим логи в консоль
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
console_handler.setLevel(logging.INFO)
logger.addHandler(console_handler)

# Проверяем наличие токена бота
if not TELEGRAM_BOT_TOKEN:
    error_msg = "ОШИБКА: TELEGRAM_BOT_TOKEN не найден в файле .env!"
    logger.error(error_msg)
    print(error_msg)
    exit(1)

# Логируем старт программы (всегда, даже если DEBUG=False)
logger.info("=" * 50)
logger.info("Запуск Telegram бота для управления задачами")
logger.info(f"База данных: {DB_FILENAME}")
logger.info(f"Режим отладки (DEBUG): {DEBUG}")
logger.info("=" * 50)

# Инициализируем менеджер базы данных
try:
    db_manager = DatabaseManager(DB_FILENAME)
    logger.info(f"База данных {DB_FILENAME} успешно инициализирована")
except Exception as e:
    logger.error(f"Ошибка при инициализации базы данных: {e}", exc_info=True)
    exit(1)

# Создаем бота и диспетчер
bot = Bot(
    token=TELEGRAM_BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

# Регистрируем роутер с обработчиками команд
dp.include_router(router)

# Внедряем db_manager в обработчики через middleware
from aiogram import BaseMiddleware
from typing import Any, Awaitable, Callable, Dict

class DatabaseMiddleware(BaseMiddleware):
    """Промежуточное ПО для передачи db_manager в обработчики"""
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    async def __call__(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        event: Any,
        data: Dict[str, Any]
    ) -> Any:
        data['db_manager'] = self.db_manager
        return await handler(event, data)

dp.message.middleware(DatabaseMiddleware(db_manager))


async def main():
    """
    Главная функция для запуска бота
    """
    try:
        logger.info("Бот запущен и готов к работе!")
        
        # Запускаем поллинг (опрос серверов Telegram)
        await dp.start_polling(bot)
    
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        import asyncio
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Получен сигнал прерывания (Ctrl+C). Остановка бота...")
