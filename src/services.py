"""services.py — бизнес-логика по ТЗ: проверка данных записи, создание, изменение и удаление.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import repository as repo
import utils
from models import Appointment

FIELD_NAMES = {
    "patient_id": "Пациент", "doctor_id": "Врач", "app_date": "Дата",
    "app_time": "Время", "status": "Статус",
}


def validate_appointment(conn, data, exclude_id=None):
    """Проверяет данные записи и возвращает СПИСОК ошибок (пустой — данные верны).

    Проверяются: обязательные поля, форматы даты и времени, рабочие часы,
    существование пациента и врача, статус, занятость слота врача.
    """
    errors = []
    # 1. обязательные поля
    for key in ("patient_id", "doctor_id", "app_date", "app_time"):
        if not str(data.get(key, "")).strip():
            errors.append("Поле «%s» обязательно для заполнения" % FIELD_NAMES[key])

    # 2. форматы и существование связанных записей
    patient_id, doctor_id = str(data.get("patient_id", "")).strip(), str(data.get("doctor_id", "")).strip()
    if patient_id and not utils.is_positive_int(patient_id):
        errors.append("Пациент: введите номер (целое число больше 0)")
    elif patient_id and not repo.patient_exists(conn, int(patient_id)):
        errors.append("Пациент с номером %s не найден" % patient_id)
    if doctor_id and not utils.is_positive_int(doctor_id):
        errors.append("Врач: введите номер (целое число больше 0)")
    elif doctor_id and not repo.doctor_exists(conn, int(doctor_id)):
        errors.append("Врач с номером %s не найден" % doctor_id)

    app_date, app_time = str(data.get("app_date", "")).strip(), str(data.get("app_time", "")).strip()
    date_ok = time_ok = False
    if app_date:
        date_ok = utils.parse_date(app_date) is not None
        if not date_ok:
            errors.append("Дата: неверный формат, нужен ГГГГ-ММ-ДД (например, 2026-12-10)")
    if app_time:
        parsed = utils.parse_time(app_time)
        time_ok = parsed is not None
        if not time_ok:
            errors.append("Время: неверный формат, нужен ЧЧ:ММ (например, 09:30)")
        elif not (utils.WORK_START <= app_time.zfill(5) < utils.WORK_END):
            time_ok = False
            errors.append("Время: приём ведётся с %s до %s" % (utils.WORK_START, utils.WORK_END))

    status = data.get("status") or "Запланирована"
    if status not in utils.STATUSES:
        errors.append("Статус: допустимо — %s" % ", ".join(utils.STATUSES))

    # 3. занятость слота (только если остальное корректно)
    if not errors and status == "Запланирована":
        busy = repo.find_busy_slot(conn, int(doctor_id), utils.parse_date(app_date).isoformat(),
                                   utils.parse_time(app_time).strftime("%H:%M"), exclude_id)
        if busy:
            errors.append("У врача уже есть запись на это время (запись №%d)" % busy)
    return errors


def create_appointment(conn, data):
    """Создаёт запись со статусом «Запланирована» и возвращает её номер.
    При ошибках валидации бросает ValueError со списком ошибок."""
    errors = validate_appointment(conn, data)
    if errors:
        raise ValueError(errors)
    appointment = Appointment(patient_id=int(data["patient_id"]), doctor_id=int(data["doctor_id"]),
                              app_date=utils.parse_date(data["app_date"]).isoformat(),
                              app_time=utils.parse_time(data["app_time"]).strftime("%H:%M"),
                              status="Запланирована")
    return repo.insert(conn, appointment)


def update_appointment_field(conn, app_id, field, value):
    """Изменяет одно поле записи. Возвращает список ошибок (пустой — успех)."""
    current = repo.get_by_id(conn, app_id)
    if current is None:
        return ["Запись не найдена"]
    if field not in repo.EDITABLE_FIELDS:
        return ["Поле «%s» изменять нельзя" % field]
    data = {k: current[k] for k in repo.EDITABLE_FIELDS}
    data[field] = value.strip()
    errors = validate_appointment(conn, data, exclude_id=app_id)
    if errors:
        return errors
    value = value.strip()
    if field in ("patient_id", "doctor_id"):
        value = int(value)
    elif field == "app_date":
        value = utils.parse_date(value).isoformat()
    elif field == "app_time":
        value = utils.parse_time(value).strftime("%H:%M")
    repo.update_field(conn, app_id, field, value)
    return []


def get_appointment(conn, app_id):
    """Запись по номеру или None."""
    return repo.get_by_id(conn, app_id)


def delete_appointment(conn, app_id):
    """Удаляет запись; True — удалена, False — такой записи нет."""
    return repo.delete(conn, app_id)
