"""auth_ui.py — окно входа (LoginWindow) и окно регистрации (RegisterWindow) из 7 дня.

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import tkinter as tk
from tkinter import ttk, messagebox

import validators as v
from ui_common import *  # noqa: F401,F403
from ui_common import (BG, CARD, BLACK, TEXT, HINT, DISABLED, FIELD_BORDER, FONT, FONT_BOLD, FONT_SMALL, FONT_TITLE,
                       HintEntry, center_window, make_modal, set_error, make_card, make_error_label,
                       styled_button, link)


# ---------- Окно входа ----------
class LoginWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.register_window = None
        self.title("Вход в систему")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)   # закрытие крестиком
        self._build()
        center_window(self)
        self.bind("<Return>", lambda _e: self.on_login())    # Enter — войти
        self.bind("<Escape>", lambda _e: self.on_close())    # Esc — выход
        make_modal(self)
        self.email.focus_set()

    def _build(self):
        shadow, card = make_card(self)
        shadow.pack(padx=40, pady=(30, 8))

        tk.Label(card, text="Вход в систему", font=FONT_TITLE, bg=CARD, fg=TEXT).pack(pady=(26, 18))

        form = tk.Frame(card, bg=CARD)
        form.pack(padx=34, fill="x")
        form.columnconfigure(0, weight=1)

        tk.Label(form, text="E-mail", font=FONT, bg=CARD, fg=TEXT, anchor="w").grid(row=0, column=0, sticky="we")
        self.email = HintEntry(form, hint="name@example.com", width=32)
        self.email.grid(row=1, column=0, sticky="we", ipady=6, pady=(2, 0))
        self.email.error_label = make_error_label(form, 2, 0)

        tk.Label(form, text="Пароль", font=FONT, bg=CARD, fg=TEXT, anchor="w").grid(
            row=3, column=0, sticky="we", pady=(10, 0))
        self.password = HintEntry(form, hint="Введите пароль", secret=True, width=32)
        self.password.grid(row=4, column=0, sticky="we", ipady=6, pady=(2, 0))
        self.password.error_label = make_error_label(form, 5, 0)

        self.show_pwd = tk.BooleanVar(value=False)
        tk.Checkbutton(form, text="Показать пароль", variable=self.show_pwd, command=self._toggle_password,
                       font=FONT_SMALL, bg=CARD, activebackground=CARD, fg=TEXT, anchor="w").grid(
            row=6, column=0, sticky="w", pady=(6, 0))

        styled_button(card, "Войти", self.on_login).pack(fill="x", padx=34, pady=(16, 10), ipady=4)

        link(card, "Регистрация", self.open_register).pack(pady=(2, 4))
        link(card, "Выход", self.on_close).pack(pady=(0, 22))

        tk.Label(self, text="Enter — войти, Esc — выход", font=("Arial", 8), bg=BG, fg=HINT).pack(pady=(0, 12))

    def _toggle_password(self):
        self.password.reveal(self.show_pwd.get())

    def _reset_marks(self):
        set_error(self.email, False)
        set_error(self.password, False)

    def on_login(self):
        email = self.email.value()
        password = self.password.value(strip=False)
        self._reset_marks()

        errors = v.validate_login(email, password)
        if errors:
            fields = {"email": self.email, "password": self.password}
            for key, message in errors.items():
                set_error(fields[key], True, message)
            messagebox.showerror("Ошибка ввода", "\n".join(errors.values()), parent=self)
            fields[next(iter(errors))].focus_set()
            return

        user = self.app.db.authenticate(email, password)
        if user is None:
            set_error(self.email, True)
            set_error(self.password, True, "Неверный e-mail или пароль")
            messagebox.showerror("Ошибка входа", "Неверный e-mail или пароль.", parent=self)
            self.password.focus_set()
            return

        self.grab_release()
        self.destroy()
        self.app.on_login_success(user)      # «Войти» открывает главное окно

    def open_register(self):
        # не допускаем двух окон регистрации одновременно
        if self.register_window is not None and self.register_window.winfo_exists():
            self.register_window.lift()
            self.register_window.focus_force()
            return
        self.register_window = RegisterWindow(self, self.app.db, self.on_registered)

    def on_registered(self, email):
        """Вызывается после успешной регистрации: подставляем e-mail в форму входа."""
        self.email.set_value(email)
        self.password.focus_set()

    def on_close(self):
        self.app.confirm_exit(parent=self)


# ---------- Окно регистрации ----------
class RegisterWindow(tk.Toplevel):
    def __init__(self, login_window, db, on_success):
        super().__init__(login_window)
        self.login_window = login_window
        self.db = db
        self.on_success = on_success
        self.title("Регистрация")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(login_window)          # окно поверх окна входа
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._row_index = 0
        self._build()
        center_window(self)
        self.bind("<Return>", lambda _e: self.submit())   # Enter — зарегистрироваться
        self.bind("<Escape>", lambda _e: self.close())    # Esc — отмена
        make_modal(self)
        self.full_name.focus_set()

    # --- построение формы ---
    def _row(self, text, widget):
        """Строка формы: подпись слева, поле справа, под полем — скрытый текст ошибки."""
        r = self._row_index
        tk.Label(self.form, text=text, font=FONT, bg=CARD, fg=TEXT, anchor="e").grid(
            row=r, column=0, sticky="e", pady=(7, 0))
        widget.grid(row=r, column=1, sticky="we", padx=(10, 0), pady=(7, 0))
        widget.error_label = make_error_label(self.form, r + 1, 1, padx=(10, 0), wraplength=280)
        self._row_index += 2

    def _boxed(self, normal_color=FIELD_BORDER):
        """Рамка-обёртка: у ttk.Combobox нет highlightbackground, поэтому подсвечиваем рамку."""
        frame = tk.Frame(self.form, bg=CARD, highlightthickness=1,
                         highlightbackground=normal_color, highlightcolor=normal_color)
        frame.normal_color = normal_color
        return frame

    def _build(self):
        shadow, card = make_card(self)
        shadow.pack(padx=30, pady=(24, 8))

        tk.Label(card, text="Регистрация", font=FONT_TITLE, bg=CARD, fg=TEXT).pack(pady=(22, 8))

        self.form = tk.Frame(card, bg=CARD)
        self.form.pack(padx=30, fill="x")
        self.form.columnconfigure(1, weight=1)

        # Entry
        self.full_name = HintEntry(self.form, hint="Иванов Иван Иванович", width=32)
        self._row("ФИО", self.full_name)
        self.email = HintEntry(self.form, hint="name@example.com")
        self._row("E-mail", self.email)
        # маска телефона: validatecommand разрешает только цифры, максимум 11
        phone_vcmd = (self.register(v.allow_phone_input), "%P")
        self.phone = HintEntry(self.form, hint="89991234567", validate="key", validatecommand=phone_vcmd)
        self._row("Телефон", self.phone)

        # Radiobutton
        self.gender_var = tk.StringVar(value="")
        self.gender_frame = self._boxed(normal_color=CARD)
        for text in ("Мужской", "Женский"):
            tk.Radiobutton(self.gender_frame, text=text, value=text, variable=self.gender_var,
                           command=lambda: set_error(self.gender_frame, False),
                           font=FONT, bg=CARD, activebackground=CARD, fg=TEXT).pack(side="left", padx=(2, 14))
        self._row("Пол", self.gender_frame)

        # Combobox: роль
        self.role_var = tk.StringVar()
        self.role_frame = self._boxed()
        self.role_box = ttk.Combobox(self.role_frame, textvariable=self.role_var, values=v.ROLES,
                                     state="readonly", font=FONT)
        self.role_box.pack(fill="x")
        self.role_box.bind("<<ComboboxSelected>>", self._on_role_change)
        self._row("Роль", self.role_frame)

        # Combobox: специальность (недоступна, пока не выбрана роль «Врач»)
        self.spec_var = tk.StringVar()
        self.spec_frame = self._boxed()
        self.spec_box = ttk.Combobox(self.spec_frame, textvariable=self.spec_var, values=v.SPECIALTIES,
                                     state="disabled", font=FONT)
        self.spec_box.pack(fill="x")
        self.spec_box.bind("<<ComboboxSelected>>", lambda _e: set_error(self.spec_frame, False))
        self._row("Специальность", self.spec_frame)

        # Пароль
        self.password = HintEntry(self.form, hint="Не менее %d символов" % v.MIN_PASSWORD_LENGTH, secret=True)
        self._row("Пароль", self.password)
        self.confirm = HintEntry(self.form, hint="Повторите пароль", secret=True)
        self._row("Повтор пароля", self.confirm)

        r = self._row_index
        # Checkbutton: показать пароль
        self.show_pwd = tk.BooleanVar(value=False)
        tk.Checkbutton(self.form, text="Показать пароль", variable=self.show_pwd,
                       command=self._toggle_password, font=FONT_SMALL, bg=CARD, activebackground=CARD,
                       fg=TEXT).grid(row=r, column=1, sticky="w", padx=(6, 0), pady=(6, 0))

        # Checkbutton: согласие на обработку ПДн (пока не отмечено, кнопка недоступна)
        self.agree_var = tk.BooleanVar(value=False)
        tk.Checkbutton(self.form, text="Согласен на обработку персональных данных (ФЗ-152)",
                       variable=self.agree_var, command=self._on_agree_toggle,
                       font=FONT_SMALL, bg=CARD, activebackground=CARD, fg=TEXT,
                       wraplength=280, justify="left").grid(row=r + 1, column=1, sticky="w", padx=(6, 0))

        buttons = tk.Frame(card, bg=CARD)
        buttons.pack(fill="x", padx=30, pady=(16, 22))
        buttons.columnconfigure(0, weight=2)
        buttons.columnconfigure(1, weight=1)
        self.submit_btn = styled_button(buttons, "Зарегистрироваться", self.submit)
        self.submit_btn.config(state="disabled", bg=DISABLED, highlightbackground=DISABLED)
        self.submit_btn.grid(row=0, column=0, sticky="we", padx=(0, 6), ipady=3)
        styled_button(buttons, "Отмена", self.close, primary=False).grid(
            row=0, column=1, sticky="we", padx=(6, 0), ipady=3)

        tk.Label(self, text="Enter — зарегистрироваться, Esc — отмена", font=("Arial", 8),
                 bg=BG, fg=HINT).pack(pady=(0, 12))

        # поля формы в порядке обхода — для подсветки и фокуса
        self.fields = {
            "full_name": self.full_name, "email": self.email, "phone": self.phone,
            "gender": self.gender_frame, "role": self.role_frame, "specialty": self.spec_frame,
            "password": self.password, "confirm": self.confirm,
        }

    # --- обработчики ---
    def _toggle_password(self):
        self.password.reveal(self.show_pwd.get())
        self.confirm.reveal(self.show_pwd.get())

    def _on_agree_toggle(self):
        if self.agree_var.get():
            self.submit_btn.config(state="normal", bg=BLACK, highlightbackground=BLACK)
        else:
            self.submit_btn.config(state="disabled", bg=DISABLED, highlightbackground=DISABLED)

    def _on_role_change(self, _event=None):
        set_error(self.role_frame, False)
        if self.role_var.get() == "Врач":
            self.spec_box.config(state="readonly")
        else:
            self.spec_var.set("")
            self.spec_box.config(state="disabled")
            set_error(self.spec_frame, False)

    def _collect(self):
        return {
            "full_name": self.full_name.value(),
            "email": self.email.value(),
            "phone": self.phone.value(),
            "gender": self.gender_var.get(),
            "role": self.role_var.get(),
            "specialty": self.spec_var.get(),
            "password": self.password.value(strip=False),
            "confirm": self.confirm.value(strip=False),
        }

    def submit(self):
        if not self.agree_var.get():        # Enter при неотмеченном согласии ничего не делает
            return
        data = self._collect()
        for widget in self.fields.values():
            set_error(widget, False)

        errors = v.validate_registration(data)
        if "email" not in errors and self.db.email_exists(data["email"]):
            errors["email"] = "Пользователь с таким e-mail уже зарегистрирован"
        if errors:
            self._show_errors(errors)
            return

        self.db.add_user(data["full_name"], data["email"], data["phone"], data["gender"],
                         data["role"], data["specialty"], data["password"])
        messagebox.showinfo("Регистрация", "Регистрация завершена.\nТеперь можно войти в систему.", parent=self)
        email = data["email"]
        self.close()
        self.on_success(email)

    def _show_errors(self, errors):
        for key, message in errors.items():
            set_error(self.fields[key], True, message)
        order = [k for k in self.fields if k in errors]    # порядок полей формы
        text = "Исправьте ошибки:\n\n" + "\n".join("• " + errors[k] for k in order)
        messagebox.showerror("Ошибка ввода", text, parent=self)
        first = self.fields[order[0]]
        if isinstance(first, tk.Frame):
            first.winfo_children()[0].focus_set()
        else:
            first.focus_set()

    def close(self):
        """«Отмена» / Esc / крестик: возврат в окно входа."""
        self.grab_release()
        self.destroy()
        if self.login_window.winfo_exists():
            make_modal(self.login_window)       # снова делаем окно входа модальным
            self.login_window.focus_force()


