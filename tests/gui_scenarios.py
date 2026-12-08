"""Сценарии ручной проверки ТЗ, выполненные через настоящие окна Tkinter (кнопки и поля нажимаются программно).

Запуск: python tests/gui_scenarios.py   (нужен экран; на сервере: xvfb-run python tests/gui_scenarios.py)
Если задана переменная SHOTS=папка, делает скриншоты окон.
"""
import os
import subprocess
import sys
import tempfile
from tkinter import messagebox

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import database, users_db, ui, auth_ui, repository as repo  # noqa: E402

SHOTS = os.environ.get("SHOTS")
LOG = []


def shot(win, name):
    if SHOTS:
        win.update(); win.update_idletasks()
        subprocess.run(["import", "-window", "root", os.path.join(SHOTS, name + ".png")], check=False)


def spy():
    """Подменяем messagebox: запоминаем сообщения, на вопросы отвечает ANSWER[0]."""
    msgs = []
    answer = [True]

    def rec(kind):
        def f(title, message, **kw):
            msgs.append((kind, message))
            return answer[0]
        return f
    for kind in ("showinfo", "showerror", "showwarning", "askyesno"):
        setattr(messagebox, kind, rec(kind))
    return msgs, answer


def make_app():
    tmp = tempfile.mkdtemp()
    conn = database.init_db(os.path.join(tmp, "p.db"))
    users = users_db.Database(os.path.join(tmp, "u.db"))
    ui.MainWindow.show_login = lambda self: None          # окно входа проверяем отдельным сценарием
    app = ui.MainWindow(users, conn)
    admin = users.authenticate("admin@polyclinic.ru", "admin12345")
    app.on_login_success(admin)
    app.update()
    return app


def report(num, name, expected, actual, ok):
    LOG.append((num, name, expected, actual, ok))
    print("%s | %s | %s | %s | %s" % (num, name, expected, actual, "✔" if ok else "✘"))


def fill_add(dlg, patient, doctor, date, time):
    dlg.fields["patient_id"].var.set(patient)
    dlg.fields["doctor_id"].var.set(doctor)
    if date:
        dlg.date.set_value(date)
    if time:
        dlg.time.set_value(time)


def run():
    msgs, answer = spy()

    # --- вход ---
    tmp = tempfile.mkdtemp()
    conn = database.init_db(os.path.join(tmp, "p.db"))
    users = users_db.Database(os.path.join(tmp, "u.db"))
    app = ui.MainWindow(users, conn)                       # окно входа открывается автоматически
    app.update()
    lw = app.login_window
    shot(app, "01_login")
    lw.email.set_value("admin@polyclinic.ru"); lw.password.set_value("wrong-pass"); lw.on_login(); app.update()
    report("L1", "Вход с неверным паролем", "Ошибка входа, окно не закрывается",
           msgs[-1][1] + "; окно входа открыто: %s" % bool(lw.winfo_exists()), msgs[-1][0] == "showerror" and bool(lw.winfo_exists()))
    lw.password.set_value("admin12345"); lw.on_login(); app.update()
    report("L2", "Вход администратором", "Открылось главное окно с таблицей записей",
           "Окно показано: %s; строк в таблице: %d" % (app.state() == "normal", len(app.tree.get_children())),
           app.state() == "normal" and len(app.tree.get_children()) == 10)
    shot(app, "02_main")
    app.destroy()
    conn.close(); users.close()

    # --- сценарии задания ---
    app = make_app(); msgs.clear()
    d = ui.AddDialog(app); app.update()
    shot(app, "03_add_dialog")
    fill_add(d, "1 — Иванов Иван Иванович", "2 — Петрова А.С. (Терапевт)", "2026-12-10", "10:00")
    d.submit(); app.update()
    rec = repo.get_by_id(app.conn, 11)
    report(1, "Добавление корректной записи", "Запись сохранена, ID возвращён",
           msgs[-1][1] + "; в БД: %s %s, статус «%s»" % (rec["app_date"], rec["app_time"], rec["status"]) if rec else "записи нет",
           rec is not None and "Номер записи: 11" in msgs[-1][1] and rec["status"] == "Запланирована")
    shot(app, "04_after_add")
    app.destroy(); app.conn.close()

    app = make_app(); msgs.clear()
    d = ui.AddDialog(app); app.update()
    fill_add(d, "1 — Иванов Иван Иванович", "2 — Петрова А.С. (Терапевт)", "", "10:00")
    d.submit(); app.update()
    shot(app, "05_validation_errors")
    report(2, "Добавление с пустым обязательным полем", "Список ошибок валидации",
           msgs[-1][1].replace("\n", " ") + "; форма осталась открытой: %s; записей в БД: %d" % (bool(d.winfo_exists()), len(repo.get_all(app.conn))),
           msgs[-1][0] == "showerror" and "Дата" in msgs[-1][1] and d.winfo_exists() and len(repo.get_all(app.conn)) == 10)
    d.close()
    # ещё два сценария на ошибки
    msgs.clear(); d = ui.AddDialog(app); app.update()
    fill_add(d, "1 — Иванов Иван Иванович", "1 — Иванов И.И. (Терапевт)", "2026-12-05", "09:00"); d.submit(); app.update()
    report(6, "Запись к врачу на занятое время", "Ошибка занятости слота", msgs[-1][1].replace("\n", " "),
           "уже есть запись" in msgs[-1][1] and len(repo.get_all(app.conn)) == 10)
    d.close(); msgs.clear(); d = ui.AddDialog(app); app.update()
    fill_add(d, "1 — Иванов Иван Иванович", "2 — Петрова А.С. (Терапевт)", "10.12.2026", "10:00"); d.submit(); app.update()
    report(7, "Неверный формат даты", "Ошибка формата даты", msgs[-1][1].replace("\n", " "), "формат" in msgs[-1][1])
    d.close()

    msgs.clear()
    app.search_entry.set_value("999"); app.find_record(); app.update()
    report(3, "Поиск несуществующего ID (999)", "Сообщение «Запись не найдена»", "%s; в карточке: «%s»" % (msgs[-1][1], app.card_text.cget("text")),
           msgs[-1][1] == "Запись не найдена")
    msgs.clear()
    app.search_entry.set_value("3"); app.find_record(); app.update()
    shot(app, "06_found")
    report(8, "Поиск существующего ID (3)", "Запись выделена, показана карточка", "Выделена запись №%s; карточка: %s" % (app.selected_id(), app.card_text.cget("text").split("\n\n")[1]),
           app.selected_id() == 3)

    msgs.clear(); answer[0] = False
    app.select(3); app.delete_record(); app.update()
    report(4, "Удаление без подтверждения (ответ «нет»)", "Отмена операции", "%s; запись №3 в БД: %s" % (msgs[-1][1], repo.get_by_id(app.conn, 3) is not None),
           repo.get_by_id(app.conn, 3) is not None)
    msgs.clear(); answer[0] = True
    app.select(3); app.delete_record(); app.update()
    report(5, "Удаление с подтверждением (ответ «да»)", "Запись удалена", "%s; запись №3 в БД: %s; строк в таблице: %d" % (msgs[-1][1], repo.get_by_id(app.conn, 3) is not None, len(app.tree.get_children())),
           repo.get_by_id(app.conn, 3) is None and len(app.tree.get_children()) == 9)

    msgs.clear(); app.select(2)
    e = ui.EditDialog(app, 2); app.update()
    shot(app, "07_edit_dialog")
    e.field_box.var.set("Статус"); e.on_field_change(); e.value_box.var.set("Отменена"); e.submit(); app.update()
    report(9, "Изменение статуса записи №2 на «Отменена»", "Поле обновлено", "%s; в БД статус: %s" % (msgs[-1][1], repo.get_by_id(app.conn, 2)["status"]),
           repo.get_by_id(app.conn, 2)["status"] == "Отменена")
    msgs.clear()
    e = ui.EditDialog(app, 2); app.update()
    e.field_box.var.set("Время"); e.on_field_change(); e.value_box.var.set("25:00"); e.submit(); app.update()
    report(10, "Изменение времени на «25:00»", "Ошибка формата, значение не меняется", "%s; в БД время: %s" % (msgs[-1][1].replace("\n", " "), repo.get_by_id(app.conn, 2)["app_time"]),
           repo.get_by_id(app.conn, 2)["app_time"] == "09:30" and msgs[-1][0] == "showerror")
    e.close()

    # --- ограничение по роли ---
    app.user = None
    pat = {"role": "Пациент", "full_name": "Тест Тест Тестович", "email": "t@t.ru", "phone": "1", "gender": "Мужской"}
    app.on_login_success(pat); app.update()
    states = [app.nav_buttons[k].cget("state") for k in ("add", "edit", "delete")]
    report(11, "Вход пациентом: кнопки изменения", "Добавить/Изменить/Удалить недоступны", ", ".join(states), states == ["disabled"] * 3)
    shot(app, "08_patient")
    app.destroy(); app.conn.close()
    ok = all(r[4] for r in LOG)
    print("\nИТОГО: %d из %d сценариев успешно" % (sum(r[4] for r in LOG), len(LOG)))
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
