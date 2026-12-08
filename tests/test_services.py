"""Автотесты бизнес-логики (unittest): python -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import database, services, repository as repo  # noqa: E402


class ServicesTest(unittest.TestCase):
    def setUp(self):
        self.conn = database.init_db(os.path.join(tempfile.mkdtemp(), "t.db"))

    def tearDown(self):
        self.conn.close()

    def good(self, **kw):
        d = {"patient_id": "1", "doctor_id": "2", "app_date": "2026-12-10", "app_time": "10:00"}
        d.update(kw)
        return d

    def test_valid_has_no_errors(self):
        self.assertEqual(services.validate_appointment(self.conn, self.good()), [])

    def test_empty_required_fields(self):
        errs = services.validate_appointment(self.conn, {"patient_id": "", "doctor_id": "", "app_date": "", "app_time": ""})
        self.assertEqual(len(errs), 4)

    def test_bad_formats(self):
        self.assertTrue(services.validate_appointment(self.conn, self.good(app_date="31.12.2026")))
        self.assertTrue(services.validate_appointment(self.conn, self.good(app_date="2026-02-30")))
        self.assertTrue(services.validate_appointment(self.conn, self.good(app_time="25:00")))
        self.assertTrue(services.validate_appointment(self.conn, self.good(app_time="07:00")))
        self.assertTrue(services.validate_appointment(self.conn, self.good(patient_id="abc")))

    def test_unknown_patient_and_doctor(self):
        self.assertEqual(len(services.validate_appointment(self.conn, self.good(patient_id="99", doctor_id="99"))), 2)

    def test_busy_slot(self):
        errs = services.validate_appointment(self.conn, self.good(doctor_id="1", app_date="2026-12-05", app_time="09:00"))
        self.assertTrue(any("уже есть запись" in e for e in errs))

    def test_create_returns_id_and_status(self):
        new_id = services.create_appointment(self.conn, self.good())
        self.assertEqual(new_id, 11)
        self.assertEqual(repo.get_by_id(self.conn, new_id)["status"], "Запланирована")

    def test_create_invalid_raises(self):
        with self.assertRaises(ValueError):
            services.create_appointment(self.conn, self.good(app_date=""))

    def test_update_and_delete(self):
        self.assertEqual(services.update_appointment_field(self.conn, 2, "status", "Отменена"), [])
        self.assertEqual(repo.get_by_id(self.conn, 2)["status"], "Отменена")
        self.assertTrue(services.update_appointment_field(self.conn, 2, "doctor_id", "99"))
        self.assertTrue(services.delete_appointment(self.conn, 2))
        self.assertFalse(services.delete_appointment(self.conn, 2))


if __name__ == "__main__":
    unittest.main()
