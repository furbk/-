"""main.py — точка входа: инициализация БД при первом запуске, затем главное окно с окном входа.

Запуск: python main.py  (из папки src)

Авторы: Шумилина, Добрынина
Дата: 08.12.2026
"""
import database
import users_db
import ui


def main(db_path=database.DB_PATH, users_path=database.USERS_DB_PATH):
    conn = database.init_db(db_path)           # БД поликлиники: таблицы и тестовые данные при первом запуске
    users = users_db.Database(users_path)      # пользователи (вход/регистрация, день 7)
    app = ui.MainWindow(users, conn)
    app.mainloop()


if __name__ == "__main__":
    main()
