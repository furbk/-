"""database.py — подключение к БД (SQLite) и инициализация таблиц по схеме 6 дня.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import os
import sqlite3

_HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_HERE, "polyclinic.db")                 # записи на приём
USERS_DB_PATH = os.path.join(_HERE, "polyclinic_users.db")     # пользователи (день 7)

# Схема повторяет SQL-скрипт 6 дня (MS SQL Server) в синтаксисе SQLite
SCHEMA = """
CREATE TABLE IF NOT EXISTS Patients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    birth_date TEXT NOT NULL,
    policy     TEXT NOT NULL UNIQUE,
    phone      TEXT
);
CREATE TABLE IF NOT EXISTS Doctors (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    cabinet   INTEGER CHECK (cabinet > 0)
);
CREATE TABLE IF NOT EXISTS Appointments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES Patients(id),
    doctor_id  INTEGER NOT NULL REFERENCES Doctors(id),
    app_date   TEXT NOT NULL,
    app_time   TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'Запланирована'
               CHECK (status IN ('Запланирована', 'Завершена', 'Отменена', 'Неявка'))
);
"""

# Тестовые данные из скрипта 6 дня (по 10 записей)
DOCTORS = [
    (1, "Иванов И.И.", "Терапевт", 204), (2, "Петрова А.С.", "Терапевт", 207),
    (3, "Сидоров П.П.", "Хирург", 310), (4, "Кузнецова М.И.", "Окулист", 105),
    (5, "Смирнов А.Н.", "ЛОР", 112), (6, "Волкова Е.Д.", "Кардиолог", 208),
    (7, "Морозов Д.С.", "Невролог", 301), (8, "Новикова О.А.", "Гинеколог", 202),
    (9, "Федоров П.А.", "Уролог", 215), (10, "Егорова В.В.", "Педиатр", 101),
]
PATIENTS = [
    (1, "Иванов Иван Иванович", "1985-05-12", "1111222233334444", "+79110001122"),
    (2, "Петрова Анна Сергеевна", "1990-08-23", "2222333344445555", "+79110002233"),
    (3, "Сидоров Олег Петрович", "1975-11-02", "3333444455556666", "+79110003344"),
    (4, "Кузнецова Мария Ивановна", "2000-01-15", "4444555566667777", "+79110004455"),
    (5, "Смирнов Алексей Николаевич", "1982-03-30", "5555666677778888", "+79110005566"),
    (6, "Волкова Елена Дмитриевна", "1998-07-07", "6666777788889999", "+79110006677"),
    (7, "Морозов Дмитрий Сергеевич", "1993-09-19", "7777888899990000", "+79110007788"),
    (8, "Новикова Ольга Александровна", "1988-12-25", "8888999900001111", "+79110008899"),
    (9, "Федоров Павел Андреевич", "1970-04-10", "9999000011112222", "+79110009900"),
    (10, "Егорова Виктория Викторовна", "1995-06-18", "0000111122223333", "+79110000011"),
]
APPOINTMENTS = [
    (1, 1, 1, "2026-12-05", "09:00", "Запланирована"), (2, 2, 2, "2026-12-05", "09:30", "Запланирована"),
    (3, 3, 3, "2026-12-05", "10:00", "Завершена"), (4, 4, 4, "2026-12-06", "11:00", "Запланирована"),
    (5, 5, 5, "2026-12-06", "11:30", "Отменена"), (6, 6, 6, "2026-12-07", "12:00", "Запланирована"),
    (7, 7, 7, "2026-12-07", "14:00", "Завершена"), (8, 8, 8, "2026-12-08", "15:00", "Запланирована"),
    (9, 9, 9, "2026-12-08", "16:00", "Неявка"), (10, 10, 10, "2026-12-09", "08:30", "Запланирована"),
]


def connect(path=DB_PATH):
    """Подключение к БД; включает проверку внешних ключей и доступ к полям по имени."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    """Создаёт таблицы сущностей, если их ещё нет."""
    conn.executescript(SCHEMA)
    conn.commit()


def seed_if_empty(conn):
    """Заполняет БД тестовыми данными при первом запуске."""
    if conn.execute("SELECT COUNT(*) FROM Doctors").fetchone()[0] > 0:
        return False
    conn.executemany("INSERT INTO Doctors VALUES (?, ?, ?, ?)", DOCTORS)
    conn.executemany("INSERT INTO Patients VALUES (?, ?, ?, ?, ?)", PATIENTS)
    conn.executemany("INSERT INTO Appointments VALUES (?, ?, ?, ?, ?, ?)", APPOINTMENTS)
    conn.commit()
    return True


def init_db(path=DB_PATH):
    """Подключается, создаёт таблицы и (при первом запуске) наполняет их. Возвращает соединение."""
    conn = connect(path)
    create_tables(conn)
    seed_if_empty(conn)
    return conn
