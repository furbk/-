"""users_db.py — хранилище пользователей (SQLite) из 7 дня. Пароли хранятся только в виде PBKDF2-хэша.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import hashlib
import hmac
import secrets
import sqlite3

ALL_ROLES = ("Пациент", "Врач", "Регистратор", "Администратор")
PBKDF2_ROUNDS = 100_000

DEFAULT_ADMIN = {
    "full_name": "Администратор Системы",
    "email": "admin@polyclinic.ru",
    "phone": "89990000000",
    "gender": "Мужской",
    "role": "Администратор",
    "specialty": None,
    "password": "admin12345",   # учебная учётная запись для проверки входа
}


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS).hex()


class Database:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        self._seed_admin()

    def _create_tables(self):
        roles = ", ".join("'%s'" % r for r in ALL_ROLES)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name     TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                phone         TEXT NOT NULL,
                gender        TEXT NOT NULL,
                role          TEXT NOT NULL CHECK (role IN (%s)),
                specialty     TEXT,
                salt          TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """ % roles
        )
        self.conn.commit()

    def _seed_admin(self):
        if not self.email_exists(DEFAULT_ADMIN["email"]):
            self.add_user(**DEFAULT_ADMIN)

    def email_exists(self, email):
        row = self.conn.execute(
            "SELECT 1 FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        return row is not None

    def add_user(self, full_name, email, phone, gender, role, specialty, password):
        salt = secrets.token_bytes(16)
        self.conn.execute(
            "INSERT INTO users (full_name, email, phone, gender, role, specialty, salt, password_hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (full_name.strip(), email.strip().lower(), phone, gender, role,
             specialty or None, salt.hex(), _hash_password(password, salt)),
        )
        self.conn.commit()

    def authenticate(self, email, password):
        """Возвращает словарь с данными пользователя или None при неверных данных."""
        row = self.conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        if row is None:
            return None
        expected = row["password_hash"]
        actual = _hash_password(password, bytes.fromhex(row["salt"]))
        if not hmac.compare_digest(expected, actual):
            return None
        user = dict(row)
        del user["salt"], user["password_hash"]
        return user

    def close(self):
        self.conn.close()
