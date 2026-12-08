"""validators.py — правила валидации форм (чистые функции, не зависят от Tkinter).

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import re

MIN_PASSWORD_LENGTH = 8
PHONE_LENGTH = 11

# Роли, доступные при самостоятельной регистрации (администратор создаётся только в БД)
ROLES = ("Пациент", "Врач", "Регистратор")
SPECIALTIES = ("Терапевт", "Хирург", "Невролог", "Педиатр", "Кардиолог", "Офтальмолог")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}$")
NAME_WORD_RE = re.compile(r"^[А-Яа-яЁёA-Za-z.-]+$")
PHONE_RE = re.compile(r"^[0-9]{%d}$" % PHONE_LENGTH)


def is_required(value):
    """Поле заполнено (не пустое и не из одних пробелов)."""
    return bool(value and value.strip())


def is_valid_email(value):
    return EMAIL_RE.match(value) is not None


def is_valid_phone(value):
    """Ровно 11 цифр, без пробелов и знаков."""
    return PHONE_RE.match(value) is not None


def is_valid_password(value):
    return len(value) >= MIN_PASSWORD_LENGTH


def is_valid_full_name(value):
    """Минимум два слова, только буквы, дефис и точка (для инициалов)."""
    words = value.split()
    return len(words) >= 2 and all(NAME_WORD_RE.match(w) for w in words)


def allow_phone_input(proposed):
    """validatecommand для поля телефона (%P — значение после правки).

    Разрешаем пустую строку и не более 11 цифр: буквы и знаки не вводятся.
    """
    return proposed == "" or re.fullmatch(r"[0-9]{1,%d}" % PHONE_LENGTH, proposed) is not None


def validate_login(email, password):
    """Возвращает {поле: сообщение}; пустой словарь — ошибок нет."""
    errors = {}
    if not is_required(email):
        errors["email"] = "Введите e-mail"
    elif not is_valid_email(email):
        errors["email"] = "Неверный формат e-mail (пример: name@example.com)"
    if not password:
        errors["password"] = "Введите пароль"
    return errors


def validate_registration(data):
    """Проверка формы регистрации. Ключи словаря ошибок идут в порядке полей формы."""
    errors = {}

    full_name = data.get("full_name", "")
    if not is_required(full_name):
        errors["full_name"] = "Введите ФИО"
    elif not is_valid_full_name(full_name):
        errors["full_name"] = "ФИО: минимум два слова, только буквы"

    email = data.get("email", "")
    if not is_required(email):
        errors["email"] = "Введите e-mail"
    elif not is_valid_email(email):
        errors["email"] = "Неверный формат e-mail (пример: name@example.com)"

    phone = data.get("phone", "")
    if not is_required(phone):
        errors["phone"] = "Введите телефон"
    elif not is_valid_phone(phone):
        errors["phone"] = "Телефон: ровно %d цифр, без пробелов и знаков" % PHONE_LENGTH

    if not data.get("gender"):
        errors["gender"] = "Выберите пол"

    role = data.get("role", "")
    if not role:
        errors["role"] = "Выберите роль"
    elif role not in ROLES:
        errors["role"] = "Недопустимая роль"
    if role == "Врач" and not data.get("specialty"):
        errors["specialty"] = "Для врача укажите специальность"

    password = data.get("password", "")
    if not password:
        errors["password"] = "Введите пароль"
    elif not is_valid_password(password):
        errors["password"] = "Пароль должен быть не короче %d символов" % MIN_PASSWORD_LENGTH

    if "password" not in errors and password != data.get("confirm", ""):
        errors["confirm"] = "Пароли не совпадают"
    elif "password" in errors and not data.get("confirm"):
        errors["confirm"] = "Повторите пароль"

    return errors
