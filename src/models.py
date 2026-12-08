"""models.py — классы сущностей (по таблицам БД из практики 6 дня). Главная сущность — «Запись на приём».

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
from dataclasses import dataclass, asdict


@dataclass
class Appointment:
    """Запись на приём (таблица Appointments)."""
    patient_id: int
    doctor_id: int
    app_date: str          # ГГГГ-ММ-ДД
    app_time: str          # ЧЧ:ММ
    status: str = "Запланирована"
    id: int = None         # присваивает СУБД при вставке

    @classmethod
    def from_row(cls, row):
        return cls(id=row["id"], patient_id=row["patient_id"], doctor_id=row["doctor_id"],
                   app_date=row["app_date"], app_time=row["app_time"], status=row["status"])

    def to_dict(self):
        return asdict(self)


@dataclass
class Patient:
    """Пациент (таблица Patients) — справочник для внешнего ключа."""
    id: int
    full_name: str
    birth_date: str
    policy: str
    phone: str = None


@dataclass
class Doctor:
    """Врач (таблица Doctors) — справочник для внешнего ключа."""
    id: int
    full_name: str
    specialty: str
    cabinet: int = None
