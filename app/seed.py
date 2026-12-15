"""Начальные данные: python -m app.seed"""
from . import db
from .security import hash_password


def seed() -> None:
    db.init_db()
    users = [
        ("manager@sc.local", "Ирина Менеджерова", "manager", "manager123"),
        ("master1@sc.local", "Пётр Мастеров", "master", "master123"),
        ("master2@sc.local", "Анна Ремонтова", "master", "master123"),
        ("client@sc.local", "Алексей Клиентов", "client", "client123"),
    ]
    with db.session() as c:
        for email, name, role, pwd in users:
            if not c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                c.execute("INSERT INTO users(email,name,password_hash,role) VALUES (?,?,?,?)",
                          (email, name, hash_password(pwd), role))
    print("Готово. Менеджер: manager@sc.local / manager123; мастер: master1@sc.local / master123; "
          "клиент: client@sc.local / client123")


if __name__ == "__main__":
    seed()
