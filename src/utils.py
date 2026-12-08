"""utils.py — вспомогательные функции: разбор и проверка форматов, карточка записи.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
from datetime import datetime

STATUSES = ("Запланирована", "Завершена", "Отменена", "Неявка")
DATE_FORMAT = "%Y-%m-%d"      # ГГГГ-ММ-ДД
TIME_FORMAT = "%H:%M"         # ЧЧ:ММ
WORK_START = "08:00"
WORK_END = "20:00"


def parse_date(text):
    """Строка ГГГГ-ММ-ДД -> date; None, если формат или дата неверны."""
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except (ValueError, AttributeError):
        return None


def parse_time(text):
    """Строка ЧЧ:ММ -> time; None, если формат или время неверны."""
    try:
        return datetime.strptime(text.strip(), TIME_FORMAT).time()
    except (ValueError, AttributeError):
        return None


def is_positive_int(text):
    """Строка — целое число больше нуля (без знаков и пробелов внутри)."""
    return isinstance(text, str) and text.strip().isdigit() and int(text) > 0


def format_card(row):
    """Одна запись -> строки «поле: значение» для карточки записи."""
    return [
        "Номер записи: %s" % row["id"],
        "Пациент: %s" % row["patient_name"],
        "Врач: %s" % row["doctor_name"],
        "Специальность: %s" % row["specialty"],
        "Дата: %s" % row["app_date"],
        "Время: %s" % row["app_time"],
        "Статус: %s" % row["status"],
    ]
