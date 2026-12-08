"""ui_common.py — оформление (чёрно-белая палитра), общие виджеты и вспомогательные функции окон (из 7 дня).

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import tkinter as tk

# ---------- Оформление: только чёрный, белый и оттенки серого ----------
BG = "#f2f2f2"            # фон окон
CARD = "#ffffff"          # карточки
SHADOW = "#b5b5b5"        # «тень» карточек
STRIP = "#e4e4e4"         # полоса навигации
BLACK = "#000000"
TEXT = "#000000"
HINT = "#8a8a8a"
FIELD_BORDER = "#9e9e9e"  # рамка поля
FIELD_FOCUS = "#000000"   # рамка поля с фокусом
ERROR = "#000000"         # ошибка без цвета: толстая чёрная рамка + текст «! ...»
DISABLED = "#bdbdbd"
FONT = ("Arial", 10)
FONT_BOLD = ("Arial", 10, "bold")
FONT_SMALL = ("Arial", 9)
FONT_ERROR = ("Arial", 9, "bold")
FONT_TITLE = ("Arial", 18, "bold")
FONT_HEADER = ("Arial", 14, "bold")

# ---------- Вспомогательные функции ----------
def short_name(full_name):
    """«Иванов Иван Иванович» -> «Иванов И.И.»"""
    parts = full_name.split()
    if len(parts) < 2:
        return full_name
    return parts[0] + " " + "".join(p[0].upper() + "." for p in parts[1:])


def center_window(win, width=None, height=None):
    """Размещает окно по центру экрана; без размеров берёт размер по содержимому."""
    win.update_idletasks()
    width = width or win.winfo_reqwidth()
    height = height or win.winfo_reqheight()
    x = (win.winfo_screenwidth() - width) // 2
    y = max((win.winfo_screenheight() - height) // 3, 0)
    win.geometry("%dx%d+%d+%d" % (width, height, x, y))


def make_modal(win):
    """Делает окно модальным (grab_set). Пока окно не отобразилось, захват невозможен —
    тогда повторяем попытку через 50 мс."""
    if not win.winfo_exists():
        return
    try:
        win.grab_set()
        win.focus_force()
    except tk.TclError:
        win.after(50, lambda: make_modal(win))


def set_error(widget, is_error, message=None):
    """Подсветка проблемного поля без цвета: рамка становится толстой и чёрной
    (highlightthickness / highlightbackground / highlightcolor), под полем появляется текст ошибки."""
    normal = getattr(widget, "normal_color", FIELD_BORDER)
    widget.config(
        highlightthickness=3 if is_error else 1,
        highlightbackground=ERROR if is_error else normal,
        highlightcolor=ERROR if is_error else FIELD_FOCUS,
    )
    label = getattr(widget, "error_label", None)
    if label is not None:
        if is_error and message:
            label.config(text="! " + message)
            label.grid()
        else:
            label.grid_remove()


def make_card(parent):
    """Белая карточка с рамкой и «тенью» справа и снизу. Возвращает (внешняя рамка, карточка);
    размещать нужно внешнюю рамку."""
    shadow = tk.Frame(parent, bg=SHADOW)
    card = tk.Frame(shadow, bg=CARD, highlightthickness=1, highlightbackground=FIELD_BORDER)
    card.pack(fill="both", expand=True, padx=(0, 4), pady=(0, 4))
    return shadow, card


def make_error_label(parent, row, column, columnspan=1, padx=0, wraplength=300):
    """Скрытая строка с текстом ошибки под полем."""
    label = tk.Label(parent, text="", font=FONT_ERROR, bg=CARD, fg=TEXT, anchor="w",
                     justify="left", wraplength=wraplength)
    label.grid(row=row, column=column, columnspan=columnspan, sticky="we", padx=padx)
    label.grid_remove()
    return label


def styled_button(parent, text, command, primary=True, width=None):
    """Основная кнопка — чёрная с белым текстом; второстепенная — белая с чёрной рамкой."""
    return tk.Button(
        parent, text=text, command=command, font=FONT_BOLD, width=width,
        bg=BLACK if primary else CARD, fg="white" if primary else TEXT,
        activebackground="#333333" if primary else STRIP,
        activeforeground="white" if primary else TEXT,
        disabledforeground="white",
        relief="flat", padx=12, pady=6, cursor="hand2",
        highlightthickness=1, highlightbackground=BLACK,
    )


def link(parent, text, command, bg=CARD):
    """Ссылка-подпись (подчёркнутый текст), как «Регистрация пациента» в макете."""
    label = tk.Label(parent, text=text, font=("Arial", 10, "underline"), bg=bg, fg=TEXT, cursor="hand2")
    label.bind("<Button-1>", lambda _e: command())
    return label


class HintEntry(tk.Entry):
    """Поле ввода с серой подсказкой (placeholder), которая исчезает при фокусе.

    value() возвращает введённый текст (пустую строку, если показана подсказка).
    """

    def __init__(self, master, hint="", secret=False, **kwargs):
        kwargs.setdefault("font", FONT)
        kwargs.setdefault("relief", "flat")
        kwargs.setdefault("fg", TEXT)
        kwargs.setdefault("bg", "white")
        kwargs.setdefault("highlightthickness", 1)
        kwargs.setdefault("highlightbackground", FIELD_BORDER)
        kwargs.setdefault("highlightcolor", FIELD_FOCUS)
        super().__init__(master, **kwargs)
        self.hint = hint
        self.secret = secret          # поле пароля: символы заменяются на «•»
        self._masked = secret
        self._hint_shown = False
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<KeyRelease>", self._on_key_release)
        self._show_hint()

    def _show_hint(self):
        if self.hint and super().get() == "":
            self._hint_shown = True
            self.config(show="", fg=HINT)
            self.insert(0, self.hint)

    def _on_focus_in(self, _event):
        if self._hint_shown:
            self._hint_shown = False
            self.delete(0, "end")
            self.config(fg=TEXT, show="\u2022" if self._masked else "")

    def _on_focus_out(self, _event):
        self._show_hint()

    def _on_key_release(self, event):
        # при вводе снимаем подсветку ошибки (кроме служебных клавиш)
        if event.keysym not in ("Tab", "ISO_Left_Tab", "Shift_L", "Shift_R", "Return", "Escape"):
            set_error(self, False)

    def value(self, strip=True):
        if self._hint_shown:
            return ""
        text = super().get()
        return text.strip() if strip else text

    def set_value(self, text):
        self._hint_shown = False
        self.delete(0, "end")
        self.config(fg=TEXT, show="\u2022" if self._masked else "")
        self.insert(0, text)

    def reveal(self, visible):
        """Показать/скрыть символы пароля."""
        if not self.secret:
            return
        self._masked = not visible
        if not self._hint_shown:
            self.config(show="" if visible else "\u2022")


