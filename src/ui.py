"""ui.py — графический интерфейс (Tkinter): главное окно «Записи на приём» и диалоги добавления/изменения.

Интерфейс только собирает ввод и показывает результат; правила проверки и SQL находятся в services.py и repository.py.
Окна входа и регистрации — в auth_ui.py, оформление и общие виджеты — в ui_common.py.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import tkinter as tk
from tkinter import ttk, messagebox

import repository as repo
import services
import utils
from auth_ui import LoginWindow
from ui_common import (BG, CARD, BLACK, TEXT, HINT, STRIP, FIELD_BORDER, FONT, FONT_BOLD, FONT_TITLE, FONT_HEADER,
                       HintEntry, center_window, make_modal, set_error, make_card, make_error_label,
                       styled_button, short_name)

ROLE_TITLE = {
    "Пациент": "Личный кабинет пациента",
    "Врач": "Рабочее место врача",
    "Регистратор": "Рабочее место регистратора",
    "Администратор": "Рабочее место администратора",
}
EDIT_ROLES = ("Регистратор", "Администратор")      # могут добавлять, изменять и удалять записи
COLUMNS = (("id", "№", 40), ("patient_name", "Пациент", 185), ("doctor_name", "Врач", 110),
           ("specialty", "Специальность", 130), ("app_date", "Дата", 85), ("app_time", "Время", 55),
           ("status", "Статус", 125))


def combo_id(text):
    """«3 — Сидоров П.П. (Хирург)» -> «3»."""
    return text.split(" — ")[0].strip()


# ---------- Диалоги ----------
class RecordDialog(tk.Toplevel):
    """Основа модальных диалогов: карточка с формой, подписи, ошибки под полями, кнопки внизу."""
    TITLE = ""
    SUBMIT_TEXT = "Сохранить"

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title(self.TITLE)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._row_index = 0
        shadow, card = make_card(self)
        shadow.pack(padx=26, pady=(20, 8))
        tk.Label(card, text=self.TITLE, font=FONT_TITLE, bg=CARD, fg=TEXT).pack(pady=(18, 8))
        self.form = tk.Frame(card, bg=CARD)
        self.form.pack(padx=26, fill="x")
        self.form.columnconfigure(1, weight=1)
        self.fields = {}
        self.build_form()
        buttons = tk.Frame(card, bg=CARD)
        buttons.pack(fill="x", padx=26, pady=(16, 20))
        styled_button(buttons, self.SUBMIT_TEXT, self.submit).pack(side="left", ipadx=8)
        styled_button(buttons, "Отмена", self.close, primary=False).pack(side="right", ipadx=8)
        tk.Label(self, text="Enter — сохранить, Esc — отмена", font=("Arial", 8), bg=BG, fg=HINT).pack(pady=(0, 10))
        center_window(self)
        self.bind("<Return>", lambda _e: self.submit())
        self.bind("<Escape>", lambda _e: self.close())
        make_modal(self)

    def build_form(self):
        raise NotImplementedError

    def row(self, key, text, widget):
        r = self._row_index
        tk.Label(self.form, text=text, font=FONT, bg=CARD, fg=TEXT, anchor="e").grid(
            row=r, column=0, sticky="e", pady=(7, 0))
        widget.grid(row=r, column=1, sticky="we", padx=(10, 0), pady=(7, 0))
        widget.error_label = make_error_label(self.form, r + 1, 1, padx=(10, 0), wraplength=300)
        self.fields[key] = widget
        self._row_index += 2

    def boxed(self):
        """Рамка-обёртка для ttk.Combobox (у него нет highlightbackground)."""
        frame = tk.Frame(self.form, bg=CARD, highlightthickness=1,
                         highlightbackground=FIELD_BORDER, highlightcolor=FIELD_BORDER)
        frame.normal_color = FIELD_BORDER
        return frame

    def combo(self, key, text, values, state="readonly", width=34):
        frame = self.boxed()
        var = tk.StringVar()
        box = ttk.Combobox(frame, textvariable=var, values=values, state=state, font=FONT, width=width)
        box.pack(fill="x")
        box.bind("<<ComboboxSelected>>", lambda _e: set_error(frame, False))
        if state != "readonly":
            box.bind("<KeyRelease>", lambda _e: set_error(frame, False))
        frame.var, frame.box = var, box
        self.row(key, text, frame)
        return frame

    def show_errors(self, errors, keys):
        """errors — список сообщений; keys — {поле: сообщение} для подсветки конкретных полей."""
        for key, message in keys.items():
            set_error(self.fields[key], True, message)
        messagebox.showerror("Ошибка ввода", "Исправьте ошибки:\n\n" + "\n".join("• " + e for e in errors), parent=self)
        if keys:
            first = self.fields[next(iter(keys))]
            (first.winfo_children()[0] if isinstance(first, tk.Frame) else first).focus_set()

    def submit(self):
        raise NotImplementedError

    def close(self):
        self.grab_release()
        self.destroy()
        self.app.focus_force()


def error_keys(errors):
    """Сопоставляет тексты ошибок services.validate_appointment полям формы (для подсветки)."""
    keys = {}
    for e in errors:
        low = e.lower()
        if "пациент" in low:
            keys.setdefault("patient_id", e)
        elif "врач" in low and "у врача уже" not in low:
            keys.setdefault("doctor_id", e)
        elif "дата" in low or "«дата»" in low:
            keys.setdefault("app_date", e)
        elif "время" in low or "у врача уже" in low:
            keys.setdefault("app_time", e)
        elif "статус" in low:
            keys.setdefault("value", e)
    return keys


class AddDialog(RecordDialog):
    TITLE = "Новая запись на приём"

    def build_form(self):
        patients = ["%d — %s" % (p["id"], p["full_name"]) for p in repo.get_patients(self.app.conn)]
        doctors = ["%d — %s (%s)" % (d["id"], d["full_name"], d["specialty"]) for d in repo.get_doctors(self.app.conn)]
        self.combo("patient_id", "Пациент", patients)
        self.combo("doctor_id", "Врач", doctors)
        self.date = HintEntry(self.form, hint="ГГГГ-ММ-ДД", width=34)
        self.row("app_date", "Дата", self.date)
        self.time = HintEntry(self.form, hint="ЧЧ:ММ", width=34)
        self.row("app_time", "Время", self.time)

    def collect(self):
        return {"patient_id": combo_id(self.fields["patient_id"].var.get()),
                "doctor_id": combo_id(self.fields["doctor_id"].var.get()),
                "app_date": self.date.value(), "app_time": self.time.value()}

    def submit(self):
        data = self.collect()
        for w in self.fields.values():
            set_error(w, False)
        errors = services.validate_appointment(self.app.conn, data)
        if errors:                                   # остаёмся в форме: повторный ввод
            self.show_errors(errors, error_keys(errors))
            return
        new_id = services.create_appointment(self.app.conn, data)
        self.close()
        self.app.refresh(select_id=new_id)
        messagebox.showinfo("Запись сохранена", "Запись сохранена. Номер записи: %d" % new_id, parent=self.app)


class EditDialog(RecordDialog):
    TITLE = "Изменение записи"

    FIELDS = (("patient_id", "Пациент"), ("doctor_id", "Врач"), ("app_date", "Дата"),
              ("app_time", "Время"), ("status", "Статус"))

    def __init__(self, app, app_id):
        self.app_id = app_id
        super().__init__(app)

    def build_form(self):
        record = services.get_appointment(self.app.conn, self.app_id)
        tk.Label(self.form, text="Запись №%d: %s, %s, %s %s" % (
            record["id"], record["patient_name"], record["doctor_name"], record["app_date"], record["app_time"]),
            font=FONT, bg=CARD, fg=TEXT, wraplength=420, justify="left").grid(row=0, column=0, columnspan=2, sticky="w")
        self._row_index = 1
        self.field_box = self.combo("field", "Поле", [t for _, t in self.FIELDS])
        self.field_box.box.bind("<<ComboboxSelected>>", self.on_field_change)
        self.value_box = self.combo("value", "Новое значение", [], state="normal")
        self.field_box.var.set(self.FIELDS[4][1])        # по умолчанию — статус
        self.on_field_change()

    def current_field(self):
        titles = {t: k for k, t in self.FIELDS}
        return titles.get(self.field_box.var.get())

    def on_field_change(self, _event=None):
        set_error(self.field_box, False)
        set_error(self.value_box, False)
        field = self.current_field()
        box, var = self.value_box.box, self.value_box.var
        var.set("")
        if field == "patient_id":
            box.config(state="readonly", values=["%d — %s" % (p["id"], p["full_name"]) for p in repo.get_patients(self.app.conn)])
        elif field == "doctor_id":
            box.config(state="readonly", values=["%d — %s (%s)" % (d["id"], d["full_name"], d["specialty"])
                                                 for d in repo.get_doctors(self.app.conn)])
        elif field == "status":
            box.config(state="readonly", values=list(utils.STATUSES))
        else:
            box.config(state="normal", values=[])
            var.set("ГГГГ-ММ-ДД" if field == "app_date" else "ЧЧ:ММ")
            box.focus_set()
            box.select_range(0, "end")

    def submit(self):
        field = self.current_field()
        for w in self.fields.values():
            set_error(w, False)
        if field is None:
            self.show_errors(["Выберите поле"], {"field": "Выберите поле"})
            return
        value = self.value_box.var.get().strip()
        if field in ("patient_id", "doctor_id"):
            value = combo_id(value)
        errors = services.update_appointment_field(self.app.conn, self.app_id, field, value)
        if errors:
            self.show_errors(errors, {"value": errors[0]})
            return
        self.close()
        self.app.refresh(select_id=self.app_id)
        messagebox.showinfo("Изменение записи", "Поле «%s» обновлено." % self.field_box.var.get(), parent=self.app)


# ---------- Главное окно ----------
class MainWindow(tk.Tk):
    def __init__(self, users_db, conn):
        super().__init__()
        self.db = users_db          # хранилище пользователей (для окон входа и регистрации)
        self.conn = conn            # БД поликлиники (записи на приём)
        self.user = None
        self.login_window = None
        self.withdraw()
        self.title("ИС поликлиники им. Чипчилинки — Записи на приём")
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.confirm_exit)
        self._style()
        self._build()
        center_window(self, 1100, 620)
        self.minsize(980, 560)
        self.show_login()

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", font=FONT, rowheight=26, background="white", fieldbackground="white",
                        foreground=TEXT, bordercolor=FIELD_BORDER)
        style.configure("Treeview.Heading", font=FONT_BOLD, background=STRIP, foreground=TEXT, relief="flat")
        style.map("Treeview", background=[("selected", BLACK)], foreground=[("selected", "white")])
        style.map("Treeview.Heading", background=[("active", "#cfcfcf")])

    def _build(self):
        self.legend = tk.Label(self, text="Статусы записи: Запланирована | Завершена | Отменена | Неявка",
                               font=("Arial", 8), bg=BG, fg=TEXT, anchor="w")
        self.legend.pack(side="bottom", fill="x", padx=22, pady=(0, 10))
        self.bottom = tk.Frame(self, bg=BG)
        self.bottom.pack(side="bottom", fill="x", padx=22, pady=(6, 8))

        header = tk.Frame(self, bg=BLACK)
        header.pack(side="top", fill="x", padx=22, pady=(18, 0))
        self.header_label = tk.Label(header, text="", font=FONT_HEADER, bg=BLACK, fg="white", anchor="w")
        self.header_label.pack(side="left", padx=14, pady=12)

        # меню — пункты 1–6 задания 4 в виде кнопочной навигации
        self.nav_frame = tk.Frame(self, bg=STRIP, highlightthickness=1, highlightbackground=FIELD_BORDER)
        self.nav_frame.pack(side="top", fill="x", padx=22, pady=(8, 0))
        inner = tk.Frame(self.nav_frame, bg=STRIP)
        inner.pack(pady=5)
        self.nav_buttons = {}
        items = (("all", "Просмотр всех записей", self.refresh), ("add", "Добавить запись", self.add_record),
                 ("find", "Поиск по номеру", self.focus_search), ("edit", "Изменить поле", self.edit_record),
                 ("delete", "Удалить запись", self.delete_record), ("exit", "Выход", self.confirm_exit))
        for i, (key, title, cmd) in enumerate(items):
            if i:
                tk.Label(inner, text="|", font=FONT, bg=STRIP, fg=TEXT).pack(side="left")
            b = tk.Button(inner, text=title, command=cmd, font=FONT, bg=STRIP, fg=TEXT, activebackground="#cfcfcf",
                          disabledforeground=HINT, relief="flat", cursor="hand2", padx=8, pady=2)
            b.pack(side="left")
            self.nav_buttons[key] = b

        # строка поиска по номеру
        search = tk.Frame(self, bg=BG)
        search.pack(side="top", fill="x", padx=22, pady=(12, 4))
        tk.Label(search, text="Номер записи:", font=FONT, bg=BG, fg=TEXT).pack(side="left")
        self.search_entry = HintEntry(search, hint="например, 3", width=14)
        self.search_entry.pack(side="left", padx=(8, 8), ipady=4)
        self.search_entry.bind("<Return>", lambda _e: self.find_record())
        styled_button(search, "Найти", self.find_record).pack(side="left", ipadx=6)
        self.count_label = tk.Label(search, text="", font=FONT, bg=BG, fg=TEXT)
        self.count_label.pack(side="right")

        # таблица и карточка записи
        body = tk.Frame(self, bg=BG)
        body.pack(side="top", fill="both", expand=True, padx=22, pady=(4, 0))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1, minsize=240)
        body.rowconfigure(0, weight=1)

        left_shadow, left = make_card(body)
        left_shadow.grid(row=0, column=0, sticky="nsew")
        self.tree = ttk.Treeview(left, columns=[c[0] for c in COLUMNS], show="headings", selectmode="browse")
        for key, title, width in COLUMNS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w" if key not in ("id",) else "center", stretch=key in ("patient_name", "doctor_name"))
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda _e: self.edit_record())
        self.tree.bind("<Delete>", lambda _e: self.delete_record())

        right_shadow, right = make_card(body)
        right_shadow.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        tk.Label(right, text="Карточка записи", font=FONT_BOLD, bg=CARD, fg=TEXT, anchor="w").pack(fill="x", padx=14, pady=(12, 4))
        self.card_text = tk.Label(right, text="Выберите запись в таблице\nили найдите её по номеру.", font=FONT,
                                  bg=CARD, fg=TEXT, justify="left", anchor="nw", wraplength=230)
        self.card_text.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    # --- вход / выход ---
    def show_login(self):
        self.withdraw()
        self.login_window = LoginWindow(self)

    def on_login_success(self, user):
        self.user = user
        role = user["role"]
        self.header_label.config(text="%s: %s" % (ROLE_TITLE.get(role, "Личный кабинет"), short_name(user["full_name"])))
        self._rebuild_bottom()
        can_edit = role in EDIT_ROLES
        for key in ("add", "edit", "delete"):
            self.nav_buttons[key].config(state="normal" if can_edit else "disabled")
        self.refresh()
        self.deiconify()
        self.lift()
        self.focus_force()

    def _rebuild_bottom(self):
        for child in self.bottom.winfo_children():
            child.destroy()
        styled_button(self.bottom, "Выход", self.confirm_exit, primary=False).pack(side="right", padx=(8, 0), ipadx=14)
        styled_button(self.bottom, "Сменить пользователя", self.logout, primary=False).pack(side="right", padx=(8, 0))
        styled_button(self.bottom, "Мой профиль", self.show_profile, primary=False).pack(side="right")
        if self.user["role"] not in EDIT_ROLES:
            tk.Label(self.bottom, text="Роль «%s»: только просмотр и поиск записей." % self.user["role"],
                     font=("Arial", 9), bg=BG, fg=HINT).pack(side="left")

    def show_profile(self):
        u = self.user
        lines = ["ФИО: %s" % u["full_name"], "E-mail: %s" % u["email"], "Телефон: %s" % u["phone"],
                 "Пол: %s" % u["gender"], "Роль: %s" % u["role"]]
        if u.get("specialty"):
            lines.append("Специальность: %s" % u["specialty"])
        messagebox.showinfo("Мой профиль", "\n".join(lines), parent=self)

    def logout(self):
        if messagebox.askyesno("Смена пользователя", "Выйти из учётной записи?", parent=self):
            self.user = None
            self.show_login()

    def confirm_exit(self, parent=None):
        """Подтверждение выхода — вызывается из всех окон (крестик, Esc, кнопка «Выход»)."""
        if messagebox.askyesno("Выход", "Закрыть приложение?", parent=parent or self):
            self.conn.close()
            self.db.close()
            self.destroy()

    # --- 1. Просмотр всех записей ---
    def refresh(self, select_id=None):
        self.tree.delete(*self.tree.get_children())
        rows = repo.get_all(self.conn)
        for r in rows:
            self.tree.insert("", "end", iid=str(r["id"]), values=[r[c[0]] for c in COLUMNS])
        self.count_label.config(text="Всего записей: %d" % len(rows))
        if select_id is not None and self.tree.exists(str(select_id)):
            self.select(select_id)
        else:
            self.show_card(None)

    def select(self, app_id):
        iid = str(app_id)
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)

    def selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def on_select(self, _event=None):
        self.show_card(self.selected_id())

    def show_card(self, app_id):
        row = services.get_appointment(self.conn, app_id) if app_id else None
        if row is None:
            self.card_text.config(text="Выберите запись в таблице\nили найдите её по номеру.")
        else:
            self.card_text.config(text="\n\n".join(utils.format_card(row)))

    # --- 2. Добавление ---
    def add_record(self):
        if self.user and self.user["role"] in EDIT_ROLES:
            AddDialog(self)

    # --- 3. Поиск по номеру ---
    def focus_search(self):
        self.search_entry.focus_set()

    def find_record(self):
        text = self.search_entry.value()
        set_error(self.search_entry, False)
        if not utils.is_positive_int(text):
            set_error(self.search_entry, True)
            messagebox.showerror("Поиск", "Номер записи — целое число больше 0.", parent=self)
            return
        row = services.get_appointment(self.conn, int(text))
        if row is None:
            self.tree.selection_remove(self.tree.selection())
            self.card_text.config(text="Запись не найдена")
            messagebox.showinfo("Поиск", "Запись не найдена", parent=self)
            return
        self.select(row["id"])

    # --- 4. Редактирование ---
    def need_selection(self):
        app_id = self.selected_id()
        if app_id is None:
            messagebox.showwarning("Выберите запись", "Сначала выберите запись в таблице\nили найдите её по номеру.", parent=self)
        return app_id

    def edit_record(self):
        if not (self.user and self.user["role"] in EDIT_ROLES):
            return
        app_id = self.need_selection()
        if app_id is not None:
            EditDialog(self, app_id)

    # --- 5. Удаление с подтверждением ---
    def delete_record(self):
        if not (self.user and self.user["role"] in EDIT_ROLES):
            return
        app_id = self.need_selection()
        if app_id is None:
            return
        if messagebox.askyesno("Удаление", "Вы уверены? да/нет\n\nУдалить запись №%d?" % app_id, parent=self):
            services.delete_appointment(self.conn, app_id)
            self.refresh()
            messagebox.showinfo("Удаление", "Запись №%d удалена." % app_id, parent=self)
        else:
            messagebox.showinfo("Удаление", "Удаление отменено.", parent=self)
