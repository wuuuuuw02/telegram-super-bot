import gspread
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Путь к твоему JSON-файлу
JSON_KEY_FILE = os.getenv("GOOGLE_SHEETS_KEY_FILE", "credentials.json")

def connect_to_sheet():
    """Подключение к Google Таблицам"""
    # Авторизация через сервисный аккаунт
    gc = gspread.service_account(filename=JSON_KEY_FILE)
    return gc

def add_request_to_sheet(name: str, phone: str, service: str):
    """Добавляет новую заявку в таблицу"""
    try:
        gc = connect_to_sheet()

        # ВАЖНО: Замени 'Твоя_Таблица' на реальное название твоей Google Таблицы!
        # Или используй gc.open_by_url("ссылка_на_таблицу")
        sh = gc.open("Telegram-bot")

        # Берем первый лист
        worksheet = sh.sheet1

        # Добавляем новую строку в конец таблицы
        worksheet.append_row([name, phone, service])

        return True
    except Exception as e:
        print(f"Ошибка при записи в Google Таблицу: {e}")
        return False
    
# 🆕 НОВАЯ ФУНКЦИЯ: Получить последние заявки
def get_last_request(limit=10):
    """Возвращает последние N заявок из таблицы"""
    try:
        gc = connect_to_sheet()
        sh = gc.open("Telegram-bot")
        worksheet = sh.sheet1

        # Получаем все данные из таблицы
        all_data = worksheet.get_all_records()

        # Берем последние N записей
        last_records = all_data[-limit:] if len(all_data) >= limit else all_data

        # Переворачиваем, чтобы последние были сверху
        last_records.reverse()

        return last_records
    except Exception as e:
        print(f"Ошибка при чтении из Google Таблицы: {e}")
        return []
    
# 🆕 НОВАЯ ФУНКЦИЯ: Получить статистику
def get_statistics():
    """Возвращает статистику по заявкам"""
    try:
        gc = connect_to_sheet()
        sh = gc.open("Telegram-bot")
        worksheet = sh.sheet1

        all_data = worksheet.get_all_records()

        # Общее количество заявок
        total = len(all_data)

        # Подсчет по типам услуг
        service_counts = {}
        for record in all_data:
            service = record.get("service", "Неизвестно")
            service_counts[service] = service_counts.get(service, 0) + 1

        return {
            "total": total,
            "by_service": service_counts
        }
    except Exception as e:
        print(f"Ошибка при получении статистики: {e}")
        return {"total": 0, "by_service": {}}