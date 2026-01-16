"""
Модуль для работы с базой данных SQLite3
Отвечает за создание таблиц и работу с задачами
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Tuple, Optional


class DatabaseManager:
    """
    Класс для управления базой данных
    Создает подключение к БД и предоставляет методы для работы с задачами
    """
    
    def __init__(self, db_filename: str):
        """
        Инициализация менеджера БД
        
        Args:
            db_filename: имя файла базы данных (например, 'tasks.db')
        """
        self.db_filename = db_filename
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """
        Создает подключение к базе данных
        
        Returns:
            Подключение к БД
        """
        return sqlite3.connect(self.db_filename)
    
    def _init_database(self):
        """
        Создает таблицу tasks, если она еще не существует
        Структура таблицы:
        - id: уникальный идентификатор задачи (автоинкремент)
        - text: текст задачи
        - user: имя пользователя, создавшего задачу
        - created_at: дата и время создания задачи
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Создаем таблицу tasks, если её еще нет
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_task(self, text: str, user: str) -> int:
        """
        Добавляет новую задачу в базу данных
        
        Args:
            text: текст задачи
            user: имя пользователя (обычно username из Telegram)
            
        Returns:
            ID созданной задачи
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Получаем текущую дату и время
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Вставляем новую задачу
        cursor.execute('''
            INSERT INTO tasks (text, user, created_at)
            VALUES (?, ?, ?)
        ''', (text, user, created_at))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return task_id
    
    def get_all_tasks(self) -> List[Tuple[int, str, str, str]]:
        """
        Получает все задачи из базы данных
        
        Returns:
            Список кортежей (id, text, user, created_at)
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Выбираем все задачи, отсортированные по дате создания (новые первыми)
        cursor.execute('''
            SELECT id, text, user, created_at
            FROM tasks
            ORDER BY created_at DESC
        ''')
        
        tasks = cursor.fetchall()
        conn.close()
        
        return tasks
    
    def get_tasks_count(self) -> int:
        """
        Возвращает количество задач в базе
        
        Returns:
            Количество задач
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM tasks')
        count = cursor.fetchone()[0]
        
        conn.close()
        return count
