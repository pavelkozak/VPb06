"""
Модуль с обработчиками команд бота
Обрабатывает команды: /start, /add, /list, /list_csv
"""
import csv
import io
import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from database.db_manager import DatabaseManager

# Создаем роутер для команд
router = Router()

# Логгер для записи действий (если DEBUG=True)
logger = logging.getLogger(__name__)


@router.message(Command("start"))
async def cmd_start(message: Message):
    """
    Обработчик команды /start
    Приветствует пользователя и показывает доступные команды
    """
    user_name = message.from_user.full_name or message.from_user.username or "Пользователь"
    
    welcome_text = (
        f"Привет, {user_name}! 👋\n\n"
        "Я бот для командной работы с задачами.\n\n"
        "Доступные команды:\n"
        "/add - добавить новую задачу\n"
        "/list - показать все задачи\n"
        "/list_csv - получить список задач в формате CSV\n"
        "/start - показать это сообщение"
    )
    
    await message.answer(welcome_text)
    logger.info(f"Пользователь {user_name} (ID: {message.from_user.id}) использовал команду /start")


@router.message(Command("add"))
async def cmd_add(message: Message, db_manager: DatabaseManager):
    """
    Обработчик команды /add
    Сохраняет задачу в базу данных
    
    Использование: /add текст задачи
    Пример: /add Купить молоко
    """
    # Получаем текст команды и аргументы после /add
    command_parts = message.text.split(' ', 1)
    
    if len(command_parts) < 2:
        # Если пользователь не указал текст задачи
        await message.answer(
            "❌ Пожалуйста, укажите текст задачи после команды /add\n\n"
            "Пример: /add Купить молоко"
        )
        logger.info(f"Пользователь {message.from_user.id} использовал /add без текста задачи")
        return
    
    task_text = command_parts[1].strip()
    
    if not task_text:
        # Если текст задачи пустой
        await message.answer("❌ Текст задачи не может быть пустым!")
        return
    
    # Получаем имя пользователя
    user_name = message.from_user.full_name or message.from_user.username or f"user_{message.from_user.id}"
    
    try:
        # Добавляем задачу в базу данных
        task_id = db_manager.add_task(task_text, user_name)
        
        await message.answer(
            f"✅ Задача успешно добавлена!\n\n"
            f"ID: {task_id}\n"
            f"Задача: {task_text}\n"
            f"Автор: {user_name}"
        )
        
        logger.info(f"Добавлена задача ID={task_id}, текст='{task_text}', пользователь={user_name}")
    
    except Exception as e:
        # Если произошла ошибка при сохранении
        await message.answer("❌ Произошла ошибка при сохранении задачи. Попробуйте позже.")
        logger.error(f"Ошибка при добавлении задачи: {e}", exc_info=True)


@router.message(Command("list"))
async def cmd_list(message: Message, db_manager: DatabaseManager):
    """
    Обработчик команды /list
    Выводит все задачи из базы данных
    """
    try:
        # Получаем все задачи из БД
        tasks = db_manager.get_all_tasks()
        
        if not tasks:
            # Если задач нет
            await message.answer("📋 Список задач пуст.\n\nИспользуйте /add для добавления задачи.")
            logger.info(f"Пользователь {message.from_user.id} запросил список задач - список пуст")
            return
        
        # Формируем текст со списком задач
        tasks_text = "📋 Список всех задач:\n\n"
        
        for task_id, task_text, user, created_at in tasks:
            tasks_text += (
                f"🔹 ID: {task_id}\n"
                f"   Задача: {task_text}\n"
                f"   Автор: {user}\n"
                f"   Создано: {created_at}\n\n"
            )
        
        # Telegram ограничивает длину сообщения до 4096 символов
        # Если текст слишком длинный, разбиваем на несколько сообщений
        if len(tasks_text) > 4000:
            # Разбиваем на части
            parts = []
            current_part = "📋 Список всех задач:\n\n"
            
            for task_id, task_text, user, created_at in tasks:
                task_str = (
                    f"🔹 ID: {task_id}\n"
                    f"   Задача: {task_text}\n"
                    f"   Автор: {user}\n"
                    f"   Создано: {created_at}\n\n"
                )
                
                if len(current_part) + len(task_str) > 4000:
                    parts.append(current_part)
                    current_part = task_str
                else:
                    current_part += task_str
            
            if current_part:
                parts.append(current_part)
            
            # Отправляем каждую часть отдельным сообщением
            for part in parts:
                await message.answer(part)
        else:
            await message.answer(tasks_text)
        
        logger.info(f"Пользователь {message.from_user.id} запросил список задач, найдено {len(tasks)} задач")
    
    except Exception as e:
        await message.answer("❌ Произошла ошибка при получении списка задач.")
        logger.error(f"Ошибка при получении списка задач: {e}", exc_info=True)


@router.message(Command("list_csv"))
async def cmd_list_csv(message: Message, db_manager: DatabaseManager):
    """
    Обработчик команды /list_csv
    Отправляет файл CSV со всеми задачами пользователю
    """
    try:
        # Получаем все задачи из БД
        tasks = db_manager.get_all_tasks()
        
        if not tasks:
            await message.answer("📋 Список задач пуст. Нет данных для экспорта.")
            logger.info(f"Пользователь {message.from_user.id} запросил CSV - список пуст")
            return
        
        # Создаем CSV файл в памяти
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Записываем заголовки
        writer.writerow(['ID', 'Задача', 'Автор', 'Дата создания'])
        
        # Записываем данные
        for task_id, task_text, user, created_at in tasks:
            writer.writerow([task_id, task_text, user, created_at])
        
        # Получаем содержимое CSV как строку
        csv_content = output.getvalue()
        output.close()
        
        # Конвертируем в байты для отправки как файл
        csv_bytes = csv_content.encode('utf-8-sig')  # utf-8-sig для корректного отображения в Excel
        
        # Отправляем файл пользователю
        from aiogram.types import BufferedInputFile
        file = BufferedInputFile(csv_bytes, filename='tasks.csv')
        
        await message.answer_document(
            document=file,
            caption=f"📊 Экспорт задач в CSV\nВсего задач: {len(tasks)}"
        )
        
        logger.info(f"Пользователь {message.from_user.id} запросил CSV файл, экспортировано {len(tasks)} задач")
    
    except Exception as e:
        await message.answer("❌ Произошла ошибка при создании CSV файла.")
        logger.error(f"Ошибка при создании CSV файла: {e}", exc_info=True)
