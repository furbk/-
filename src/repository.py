"""repository.py — доступ к данным (CRUD) для сущности «Запись на приём». Только SQL, без бизнес-правил.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
from models import Appointment

_SELECT = """
SELECT a.id, a.patient_id, a.doctor_id, a.app_date, a.app_time, a.status,
       p.full_name AS patient_name, d.full_name AS doctor_name, d.specialty AS specialty
FROM Appointments a
JOIN Patients p ON p.id = a.patient_id
JOIN Doctors  d ON d.id = a.doctor_id
"""

EDITABLE_FIELDS = ("patient_id", "doctor_id", "app_date", "app_time", "status")


def get_all(conn):
    return [dict(r) for r in conn.execute(_SELECT + " ORDER BY a.app_date, a.app_time, a.id")]


def get_by_id(conn, app_id):
    row = conn.execute(_SELECT + " WHERE a.id = ?", (app_id,)).fetchone()
    return dict(row) if row else None


def insert(conn, appointment: Appointment):
    cur = conn.execute(
        "INSERT INTO Appointments (patient_id, doctor_id, app_date, app_time, status) VALUES (?, ?, ?, ?, ?)",
        (appointment.patient_id, appointment.doctor_id, appointment.app_date,
         appointment.app_time, appointment.status))
    conn.commit()
    return cur.lastrowid


def update_field(conn, app_id, field, value):
    if field not in EDITABLE_FIELDS:          # имя столбца нельзя передать параметром — проверяем по белому списку
        raise ValueError("Недопустимое поле: %s" % field)
    cur = conn.execute("UPDATE Appointments SET %s = ? WHERE id = ?" % field, (value, app_id))
    conn.commit()
    return cur.rowcount > 0


def delete(conn, app_id):
    cur = conn.execute("DELETE FROM Appointments WHERE id = ?", (app_id,))
    conn.commit()
    return cur.rowcount > 0


def patient_exists(conn, patient_id):
    return conn.execute("SELECT 1 FROM Patients WHERE id = ?", (patient_id,)).fetchone() is not None


def doctor_exists(conn, doctor_id):
    return conn.execute("SELECT 1 FROM Doctors WHERE id = ?", (doctor_id,)).fetchone() is not None


def find_busy_slot(conn, doctor_id, app_date, app_time, exclude_id=None):
    """Id активной записи к этому врачу на это же время (или None)."""
    row = conn.execute(
        "SELECT id FROM Appointments WHERE doctor_id = ? AND app_date = ? AND app_time = ? "
        "AND status = 'Запланирована' AND id != ?",
        (doctor_id, app_date, app_time, exclude_id or -1)).fetchone()
    return row["id"] if row else None


def get_patients(conn):
    return [dict(r) for r in conn.execute("SELECT id, full_name FROM Patients ORDER BY id")]


def get_doctors(conn):
    return [dict(r) for r in conn.execute("SELECT id, full_name, specialty, cabinet FROM Doctors ORDER BY id")]
