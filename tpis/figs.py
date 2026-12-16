"""Иллюстрации к отчётам ТПИС по теме «ИС управления заявками сервисного центра»."""
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).parent))
from diagrams import IMG, diagram  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ ЛР1
def l1_structure():
    n = {
        "cl": dict(x=1.2, y=3.2, w=1.8, h=0.9, text="Клиент", shape="ellipse"),
        "rec": dict(x=4.0, y=5.4, w=2.6, h=0.9, text="Приёмка\n(менеджер)"),
        "dia": dict(x=4.0, y=3.2, w=2.6, h=0.9, text="Диагностика\n(мастер)"),
        "rep": dict(x=7.2, y=3.2, w=2.6, h=0.9, text="Ремонт\n(мастер)"),
        "stk": dict(x=7.2, y=5.4, w=2.6, h=0.9, text="Склад\nзапчастей"),
        "iss": dict(x=10.4, y=3.2, w=2.6, h=0.9, text="Выдача\n(менеджер)"),
        "acc": dict(x=10.4, y=5.4, w=2.6, h=0.9, text="Бухгалтерия"),
        "log": dict(x=4.0, y=6.9, w=4.2, h=0.8, shape="db", text="Бумажный журнал заявок / Excel"),
    }
    e = [("cl", "rec", "сдаёт технику"), ("rec", "dia", "заказ-наряд"), ("dia", "rep", "согласование"),
         ("stk", "rep", "запчасти"), ("rep", "iss", "готово"), ("iss", "cl", "выдача",
                                                              {"from": (0, -1), "to": (0, -1), "via": [(10.4, 2.0), (1.2, 2.0)], "at": (5.8, 1.85)}),
         ("iss", "acc", "оплата"), ("rec", "log", "запись", {"at": (4.6, 6.2)})]
    return diagram("l1_structure", n, e, size=(11, 5.6), xlim=(0, 11.8), ylim=(1.4, 7.5))


def l1_flows():
    n = {
        "cl": dict(x=1.0, y=4.0, w=1.6, h=0.8, shape="ellipse", text="Клиент"),
        "rec": dict(x=4.5, y=4.0, w=2.2, h=0.8, text="Приёмщик"),
        "mas": dict(x=8.0, y=4.0, w=2.2, h=0.8, text="Мастер"),
        "man": dict(x=4.5, y=1.2, w=2.2, h=0.8, text="Менеджер /\nрук-ль"),
        "d1": dict(x=2.7, y=5.6, w=2.6, h=0.6, shape="note", text="Акт приёма-передачи"),
        "d2": dict(x=6.3, y=5.6, w=2.4, h=0.6, shape="note", text="Заказ-наряд"),
        "d3": dict(x=10.0, y=2.4, w=2.6, h=0.6, shape="note", text="Акт выполненных работ"),
    }
    e = [("cl", "rec", "устройство, описание\nнеисправности", {"at": (2.7, 4.45)}),
         ("rec", "mas", "заказ-наряд", {"at": (6.3, 4.3)}),
         ("mas", "man", "отчёт о ремонте,\nзапчасти", {"at": (6.6, 2.5)}),
         ("man", "cl", "акт и выдача\nтехники", {"from": (-1, 0), "to": (0, -1), "via": [(1.0, 1.2)], "at": (2.5, 1.45)}),
         ("rec", "d1", "", {"ls": ":"}), ("rec", "d2", "", {"ls": ":"}), ("man", "d3", "", {"ls": ":"})]
    return diagram("l1_flows", n, e, size=(11, 5.5), xlim=(0, 11.5), ylim=(0.5, 6.2))


def l1_algo():
    n = {
        "b": dict(x=4, y=11.4, w=2.0, h=0.55, shape="start", text="Начало"),
        "1": dict(x=4, y=10.5, w=4.4, h=0.6, text="Клиент обращается в центр"),
        "2": dict(x=4, y=9.5, w=4.4, h=0.6, text="Приём и запись в журнал, акт приёма"),
        "3": dict(x=4, y=8.5, w=4.4, h=0.6, text="Диагностика, оценка стоимости"),
        "4": dict(x=4, y=7.3, w=3.4, h=1.0, shape="diamond", text="Клиент\nсогласен?"),
        "5": dict(x=4, y=6.0, w=4.4, h=0.6, text="Ремонт, заказ запчастей"),
        "6": dict(x=4, y=5.0, w=4.4, h=0.6, text="Звонок клиенту о готовности"),
        "7": dict(x=4, y=4.0, w=4.4, h=0.6, text="Выдача, оплата, акт выполненных работ"),
        "x": dict(x=8.3, y=7.3, w=2.6, h=0.6, text="Возврат без ремонта"),
        "e": dict(x=4, y=3.0, w=2.0, h=0.55, shape="start", text="Конец"),
    }
    e = [("b", "1"), ("1", "2"), ("2", "3"), ("3", "4"), ("4", "5", "да", {"at": (4.25, 6.65)}),
         ("4", "x", "нет", {"at": (6.4, 7.5)}), ("5", "6"), ("6", "7"), ("7", "e"),
         ("x", "e", "", {"from": (0, -1), "to": (1, 0), "via": [(8.3, 3.0)]})]
    return diagram("l1_algo", n, e, size=(7, 8), xlim=(1, 10), ylim=(2.6, 11.9))


# ------------------------------------------------------------------ ЛР2
def l2_structure():
    n = {
        "ui": dict(x=5, y=6.0, w=9.0, h=0.8, fill="#e8f5e9", text="Веб-интерфейс (клиент, мастер, менеджер)", weight="bold"),
        "p1": dict(x=1.6, y=4.2, w=2.8, h=0.9, text="Приём и учёт\nзаявок"),
        "p2": dict(x=5.0, y=4.2, w=2.8, h=0.9, text="Ведение ремонта\n(статусы, запчасти)"),
        "p3": dict(x=8.4, y=4.2, w=2.8, h=0.9, text="Уведомления и\nкомментарии"),
        "p4": dict(x=3.3, y=2.6, w=2.8, h=0.9, text="Отчётность и\nэкспорт"),
        "p5": dict(x=6.7, y=2.6, w=2.8, h=0.9, text="Импорт заявок\nиз CSV"),
        "db": dict(x=5, y=0.9, w=5.5, h=0.8, shape="db", text="База данных заявок"),
    }
    d = {"arrow": "<|-|>"}
    e = [("ui", "p1", "", d), ("ui", "p2", "", d), ("ui", "p3", "", d), ("p1", "db", "", {"from": (0, -1), "to": (-1, 0.5)}),
         ("p2", "db", ""), ("p3", "db", "", {"from": (0, -1), "to": (1, 0.5)}), ("p4", "db", ""), ("p5", "db", "")]
    return diagram("l2_structure", n, e, size=(10, 6), xlim=(-0.3, 10.3), ylim=(0.3, 6.8))


def l2_compare(names, metrics, scores):
    import numpy as np
    fig, ax = plt.subplots(figsize=(9, 4.6))
    w = 0.8 / len(names)
    x = np.arange(len(metrics))
    for i, nm in enumerate(names):
        ax.bar(x + i * w - 0.4 + w / 2, scores[i], w, label=nm)
    ax.set_xticks(x, metrics, rotation=20, ha="right")
    ax.set_ylabel("Оценка, баллы (1–5)")
    ax.set_ylim(0, 5.5)
    ax.legend(ncol=2, fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    p = IMG / "l2_compare.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ ЛР3
def l3_usecase():
    n = {
        "c": dict(x=0.8, y=5.6, shape="actor", text="Клиент"),
        "m": dict(x=0.8, y=2.1, shape="actor", text="Менеджер"),
        "w": dict(x=11.4, y=4.3, shape="actor", text="Мастер"),
        "u1": dict(x=4.2, y=6.9, w=3.4, h=0.75, shape="ellipse", text="Зарегистрироваться / войти"),
        "u2": dict(x=4.2, y=6.0, w=3.4, h=0.75, shape="ellipse", text="Создать заявку"),
        "u3": dict(x=4.2, y=5.1, w=3.4, h=0.75, shape="ellipse", text="Отслеживать статус, уведомления"),
        "u4": dict(x=4.2, y=4.2, w=3.4, h=0.75, shape="ellipse", text="Отменить новую заявку"),
        "u5": dict(x=4.2, y=3.1, w=3.4, h=0.75, shape="ellipse", text="Назначить мастера"),
        "u6": dict(x=8.6, y=4.9, w=3.2, h=0.75, shape="ellipse", text="Сменить статус заявки"),
        "u7": dict(x=8.6, y=3.8, w=3.2, h=0.75, shape="ellipse", text="Указать запчасти и стоимость"),
        "u8": dict(x=4.2, y=2.1, w=3.4, h=0.75, shape="ellipse", text="Искать заявки, отчёты"),
        "u9": dict(x=4.2, y=1.1, w=3.4, h=0.75, shape="ellipse", text="Импорт / экспорт CSV"),
    }
    e = [("c", "u1", "", {"arrow": "-"}), ("c", "u2", "", {"arrow": "-"}), ("c", "u3", "", {"arrow": "-"}),
         ("c", "u4", "", {"arrow": "-"}), ("m", "u5", "", {"arrow": "-"}),
         ("m", "u8", "", {"arrow": "-"}), ("m", "u9", "", {"arrow": "-"}),
         ("w", "u6", "", {"arrow": "-"}), ("w", "u7", "", {"arrow": "-"})]
    return diagram("l3_usecase", n, e, size=(11, 6.2), xlim=(-0.3, 12.4), ylim=(0.5, 7.5))


def l3_activity():
    n = {
        "b": dict(x=1.2, y=7.2, w=0.35, h=0.35, shape="start", fill="black", text=""),
        "a": dict(x=1.2, y=6.0, w=2.0, h=0.7, shape="round", text="Создать заявку"),
        "b2": dict(x=1.2, y=4.8, w=2.0, h=0.7, shape="round", text="Валидация данных"),
        "a2": dict(x=1.2, y=3.6, w=2.0, h=0.7, shape="round", text="Присвоить номер,\nуведомить"),
        "m1": dict(x=4.6, y=3.6, w=2.0, h=0.7, shape="round", text="Назначить мастера"),
        "w1": dict(x=7.8, y=3.6, w=2.0, h=0.7, shape="round", text="Диагностика"),
        "d": dict(x=7.8, y=4.9, w=2.0, h=0.9, shape="diamond", text="Согласие?"),
        "w2": dict(x=7.8, y=6.2, w=2.0, h=0.7, shape="round", text="Ремонт,\nзапчасти"),
        "w3": dict(x=11.0, y=6.2, w=2.0, h=0.7, shape="round", text="Готово к выдаче"),
        "m2": dict(x=11.0, y=4.6, w=2.0, h=0.7, shape="round", text="Выдача клиенту"),
        "x": dict(x=4.6, y=5.4, w=2.0, h=0.7, shape="round", text="Отмена"),
        "e2": dict(x=3.0, y=5.4, w=0.4, h=0.4, shape="start", fill="black", text=""),
        "e": dict(x=11.0, y=3.3, w=0.4, h=0.4, shape="start", fill="black", text=""),
    }
    e = [("b", "a"), ("a", "b2"), ("b2", "a2", "верно", {"at": (1.6, 4.2)}), ("a2", "m1"), ("m1", "w1"), ("w1", "d"),
         ("d", "w2", "да", {"at": (8.1, 5.55)}), ("d", "x", "нет", {"at": (6.2, 5.2)}), ("w2", "w3"), ("w3", "m2"), ("m2", "e"),
         ("b2", "a", "ошибка", {"from": (-1, 0), "to": (-1, 0), "via": [(0.05, 4.8), (0.05, 6.0)], "at": (0.25, 5.4), "fs": 8}),
         ("x", "e2")]
    return diagram("l3_activity", n, e, size=(11.5, 5.2), xlim=(-0.4, 12.4), ylim=(2.8, 7.6))


def l3_algo():
    n = {
        "b": dict(x=5, y=11.2, w=2.0, h=0.55, shape="start", text="Начало"),
        "1": dict(x=5, y=10.3, w=6.4, h=0.6, text="Вход: заявка R, новый статус S, пользователь U"),
        "2": dict(x=5, y=9.2, w=4.2, h=0.9, shape="diamond", text="У U есть права?"),
        "3": dict(x=5, y=8.0, w=4.4, h=0.9, shape="diamond", text="Переход (статус R → S)\nдопустим?"),
        "4": dict(x=5, y=6.7, w=6.4, h=0.6, text="Если S = «Готова»: итог = оценка + Σ запчастей"),
        "5": dict(x=5, y=5.7, w=5.0, h=0.6, text="Обновить статус, дату, дату закрытия"),
        "6": dict(x=5, y=4.7, w=5.0, h=0.6, text="Записать событие в историю"),
        "7": dict(x=5, y=3.7, w=5.0, h=0.6, text="Создать уведомление клиенту"),
        "8": dict(x=5, y=2.7, w=3.0, h=0.6, text="Вернуть новый статус"),
        "err": dict(x=10.0, y=8.6, w=2.6, h=0.7, text="Ошибка 403 / 409"),
        "e": dict(x=5, y=1.8, w=2.0, h=0.55, shape="start", text="Конец"),
    }
    e = [("b", "1"), ("1", "2"), ("2", "3", "да", {"at": (5.25, 8.65)}),
         ("2", "err", "нет", {"from": (1, 0), "to": (0, 1), "via": [(10.0, 9.2)], "at": (7.6, 9.4)}),
         ("3", "4", "да", {"at": (5.25, 7.35)}), ("3", "err", "нет", {"from": (1, 0), "to": (0, -1), "via": [(10.0, 8.0)], "at": (7.6, 8.2)}),
         ("4", "5"), ("5", "6"), ("6", "7"), ("7", "8"), ("8", "e"),
         ("err", "e", "", {"from": (1, 0), "to": (1, 0), "via": [(11.7, 8.6), (11.7, 1.8)]})]
    return diagram("l3_algo", n, e, size=(8, 10), xlim=(1.4, 12.2), ylim=(1.3, 11.6))


# ------------------------------------------------------------------ ЛР5
ENT = {
    "users": ("Пользователь", ["PK id", "email", "name", "phone", "password_hash", "role", "created_at"]),
    "requests": ("Заявка", ["PK id", "number", "FK client_id", "FK master_id", "device_type", "brand_model", "serial",
                            "problem", "status", "priority", "estimate_cost", "final_cost", "created_at", "closed_at"]),
    "history": ("История статусов", ["PK id", "FK request_id", "FK author_id", "old_status", "new_status", "comment", "created_at"]),
    "comments": ("Комментарий", ["PK id", "FK request_id", "FK author_id", "text", "created_at"]),
    "parts": ("Запчасть", ["PK id", "FK request_id", "name", "qty", "price"]),
    "notifications": ("Уведомление", ["PK id", "FK user_id", "FK request_id", "message", "is_read", "created_at"]),
    "tokens": ("Токен сессии", ["token (PK)", "FK user_id", "created_at"]),
}
PHYS = {
    "users": ["INTEGER", "TEXT", "TEXT", "TEXT", "TEXT", "TEXT", "TEXT"],
    "requests": ["INTEGER", "TEXT", "INTEGER", "INTEGER", "TEXT", "TEXT", "TEXT", "TEXT", "TEXT", "TEXT", "REAL", "REAL", "TEXT", "TEXT"],
    "history": ["INTEGER", "INTEGER", "INTEGER", "TEXT", "TEXT", "TEXT", "TEXT"],
    "comments": ["INTEGER", "INTEGER", "INTEGER", "TEXT", "TEXT"],
    "parts": ["INTEGER", "INTEGER", "TEXT", "INTEGER", "REAL"],
    "notifications": ["INTEGER", "INTEGER", "INTEGER", "TEXT", "INTEGER", "TEXT"],
    "tokens": ["TEXT", "INTEGER", "TEXT"],
}


def l5_er(name, physical=False):
    pos = {"users": (2.0, 7.3), "tokens": (2.0, 2.0), "requests": (8.2, 7.0), "history": (14.2, 9.6),
           "comments": (14.2, 5.6), "parts": (14.2, 2.4), "notifications": (8.2, 1.3)}
    fig, ax = plt.subplots(figsize=(14, 9.5))
    ax.set_xlim(-0.8, 16.8)
    ax.set_ylim(-1.2, 11.8)
    ax.axis("off")
    boxes = {}
    rh = 0.36
    for key, (title, attrs) in ENT.items():
        x, y = pos[key]
        shown = [f"{a}  {PHYS[key][i]}" if physical else a for i, a in enumerate(attrs)]
        title = key if physical else title
        w = 3.5 if physical else 2.9
        h = rh * (len(shown) + 1)
        top = y + h / 2
        ax.add_patch(Rectangle((x - w / 2, top - rh), w, rh, fc="#cfd8dc", ec="black"))
        ax.text(x, top - rh / 2, title, ha="center", va="center", fontweight="bold", fontsize=10)
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h - rh, fc="white", ec="black"))
        for i, a in enumerate(shown):
            ax.text(x - w / 2 + 0.1, top - rh - rh / 2 - rh * i, a, ha="left", va="center", fontsize=8.5)
        boxes[key] = (x, y, w, h)

    def link(a, b, label, side_a="r", side_b="l", dy=0.0):
        xa, ya, wa, ha = boxes[a]
        xb, yb, wb, hb = boxes[b]
        pa = (xa + wa / 2, ya + dy) if side_a == "r" else (xa - wa / 2, ya + dy) if side_a == "l" else (xa, ya + (ha / 2 if side_a == "t" else -ha / 2))
        pb = (xb - wb / 2, yb + dy) if side_b == "l" else (xb + wb / 2, yb + dy) if side_b == "r" else (xb, yb + (hb / 2 if side_b == "t" else -hb / 2))
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="black", lw=1)
        ax.text(pa[0] + (0.1 if side_a == "r" else -0.35 if side_a == "l" else 0.1), pa[1] + 0.12, "∞", fontsize=12)
        ax.text(pb[0] + (-0.3 if side_b == "l" else 0.1 if side_b == "r" else 0.1), pb[1] + 0.12, "1", fontsize=10)
        ax.text((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 0.18, label, ha="center", fontsize=8.5, style="italic",
                bbox=dict(fc="white", ec="none", pad=1))

    link("requests", "users", "клиент / мастер", "l", "r", 0.5)
    link("history", "requests", "статусы заявки", "l", "r", 0.0)
    link("comments", "requests", "обсуждение", "l", "r", 0.0)
    link("parts", "requests", "использовано в", "l", "r", -0.6)
    link("notifications", "requests", "по заявке", "t", "b")
    link("tokens", "users", "сессии", "t", "b")
    p = IMG / f"{name}.png"
    fig.savefig(p, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return p


def l5_state():
    n = {
        "b": dict(x=0.6, y=3, w=0.35, h=0.35, shape="start", fill="black", text=""),
        "new": dict(x=2.4, y=3, w=2.0, h=0.8, shape="round", text="Новая"),
        "dia": dict(x=5.2, y=3, w=2.0, h=0.8, shape="round", text="Диагностика"),
        "wa": dict(x=8.0, y=4.6, w=2.2, h=0.8, shape="round", text="Ожидает\nсогласования"),
        "wp": dict(x=8.0, y=1.4, w=2.2, h=0.8, shape="round", text="Ожидает\nзапчасти"),
        "rep": dict(x=11.0, y=3, w=2.0, h=0.8, shape="round", text="В ремонте"),
        "rdy": dict(x=13.8, y=3, w=2.0, h=0.8, shape="round", text="Готова"),
        "iss": dict(x=16.4, y=3, w=2.0, h=0.8, shape="round", text="Выдана"),
        "can": dict(x=5.2, y=0.6, w=2.0, h=0.7, shape="round", text="Отменена"),
        "e": dict(x=18.2, y=3, w=0.4, h=0.4, shape="start", fill="black", text=""),
    }
    e = [("b", "new"), ("new", "dia", "диагностика", {"at": (3.8, 3.35), "fs": 8}),
         ("dia", "wa", "", {}), ("dia", "rep", "ремонт без согласования", {"from": (1, -0.2), "to": (-1, -0.2), "at": (6.9, 2.75), "fs": 8}),
         ("wa", "rep", ""), ("wa", "wp", "", {"from": (0, -1), "to": (0, 1), "at": (8.3, 3.0), "fs": 8}),
         ("wp", "rep", ""), ("rep", "rdy", "готово", {"at": (12.4, 3.35), "fs": 8}),
         ("rdy", "iss", "выдача", {"at": (15.1, 3.35), "fs": 8}), ("iss", "e"),
         ("new", "can", "отмена", {"at": (3.6, 1.7), "fs": 8}),
         ("rdy", "rep", "доработка", {"from": (0, -1), "to": (0.5, -1), "via": [(13.8, 1.9), (11.5, 1.9)], "at": (12.8, 1.7), "fs": 8})]
    return diagram("l5_state", n, e, size=(13, 4.4), xlim=(0, 18.9), ylim=(0.0, 5.4))


def l5_objects():
    n = {
        "ui": dict(x=5.5, y=6.6, w=3.2, h=0.8, text="static/index.html\n(веб-интерфейс)", weight="bold"),
        "api": dict(x=5.5, y=5.0, w=3.6, h=0.9, text="main.py\nREST API (маршруты, права)", weight="bold"),
        "wf": dict(x=1.4, y=3.4, w=2.6, h=0.8, text="workflow.py\nстатусы, переходы, SLA"),
        "imp": dict(x=4.2, y=3.4, w=2.6, h=0.8, text="importer.py\nвалидация CSV"),
        "sec": dict(x=7.0, y=3.4, w=2.6, h=0.8, text="security.py\nхеш, токены"),
        "db": dict(x=9.2, y=2.4, w=2.8, h=0.8, text="db.py\nсессии, схема"),
        "sql": dict(x=9.2, y=0.9, w=2.8, h=0.7, shape="db", text="SQLite"),
    }
    d = {"ls": "--"}
    e = [("ui", "api", "HTTP/JSON", {"ls": "--", "at": (6.6, 5.9), "fs": 8}), ("api", "wf", "", d), ("api", "imp", "", d), ("api", "sec", "", d),
         ("api", "db", "", {"ls": "--", "from": (1, -0.6), "to": (-0.2, 1)}), ("db", "sql", "", d)]
    return diagram("l5_objects", n, e, size=(9.5, 6.4), xlim=(-0.3, 10.8), ylim=(0.3, 7.2))


# ------------------------------------------------------------------ ЛР6
def l6_branches():
    lanes = {"main": 5, "fix/v1.0.1-csv-injection": 4, "iter/v1.1-sessions": 3, "iter/v2.0-sla": 2, "iter/v2.1-sla-normal": 1, "iter/v2.1-dev2-sla-low (KvitselV2)": 0}
    colors = {"main": "#3b5998", "fix/v1.0.1-csv-injection": "#c62828", "iter/v1.1-sessions": "#2e7d32", "iter/v2.0-sla": "#ef6c00", "iter/v2.1-sla-normal": "#6a1b9a", "iter/v2.1-dev2-sla-low (KvitselV2)": "#00838f"}
    fig, ax = plt.subplots(figsize=(13, 5))
    for lane, y in lanes.items():
        ax.text(-0.3, y, lane, ha="right", va="center", fontsize=9.5, color=colors[lane])
    ax.plot([0, 13], [5, 5], color=colors["main"], lw=2)
    ax.plot([1, 2, 3, 4.3], [5, 4, 4, 5], color=colors["fix/v1.0.1-csv-injection"], lw=2)
    ax.plot([1, 2.5, 4, 6.2, 6.2], [5, 3, 3, 3, 5], color=colors["iter/v1.1-sessions"], lw=2)
    ax.plot([6.2, 7, 8.2, 9.4], [5, 2, 2, 5], color=colors["iter/v2.0-sla"], lw=2)
    ax.plot([9.4, 10.2, 11, 12], [5, 1, 1, 5], color=colors["iter/v2.1-sla-normal"], lw=2)
    ax.plot([9.4, 10.6, 11.6, 13], [5, 0, 0, 5], color=colors["iter/v2.1-dev2-sla-low (KvitselV2)"], lw=2)
    pts = [("main", 0, "init"), ("main", 1, "v1.0.0"), ("main", 4.3, "v1.0.1\n(merge fix)"), ("main", 6.2, "v1.1.0\n(конфликт)"),
           ("main", 9.4, "v2.0.0"), ("main", 13, "v2.1.0\n(конфликт)"), ("main", 12, "merge"),
           ("iter/v2.1-sla-normal", 11, ""), ("iter/v2.1-dev2-sla-low (KvitselV2)", 11.6, ""),
           ("fix/v1.0.1-csv-injection", 2, ""), ("fix/v1.0.1-csv-injection", 3, ""),
           ("iter/v1.1-sessions", 2.5, ""), ("iter/v1.1-sessions", 4, ""),
           ("iter/v2.0-sla", 7, ""), ("iter/v2.0-sla", 8.2, "")]
    for lane, x, label in pts:
        y = lanes[lane]
        ax.add_patch(plt.Circle((x, y), 0.12, color=colors[lane], zorder=3))
        if label:
            ax.text(x, y + 0.28, label, ha="center", va="bottom", fontsize=9)
    ax.set_xlim(-6.5, 13.8)
    ax.set_ylim(-0.7, 6.2)
    ax.axis("off")
    p = IMG / "l6_branches.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ ЛР7
def l7_riskmap(placement):
    colors = [["#a5d6a7", "#a5d6a7", "#ffcc80"],
              ["#a5d6a7", "#ffcc80", "#ef9a9a"],
              ["#ffcc80", "#ef9a9a", "#ef9a9a"]]
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for sev in range(3):
        for prob in range(3):
            ax.add_patch(Rectangle((prob, 2 - sev), 1, 1, fc=colors[sev][prob], ec="black"))
            codes = placement.get((prob + 1, sev + 1), [])
            ax.text(prob + 0.5, 2 - sev + 0.5, "\n".join(", ".join(codes[i:i + 3]) for i in range(0, len(codes), 3)),
                    ha="center", va="center", fontsize=11)
    ax.plot([0, 1, 1, 2, 2, 3], [1, 1, 2, 2, 3, 3], color="black", lw=3)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, 3)
    ax.set_xticks([0.5, 1.5, 2.5], ["Низкая (1)", "Средняя (2)", "Высокая (3)"])
    ax.set_yticks([2.5, 1.5, 0.5], ["Незначительная (1)", "Умеренная (2)", "Тяжёлая (3)"])
    ax.set_xlabel("Вероятность реализации риска →")
    ax.set_ylabel("← Существенность последствий")
    p = IMG / "l7_riskmap.png"
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p
