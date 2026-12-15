"""Жизненный цикл заявки."""

STATUSES = {
    "new": "Новая",
    "diagnostics": "Диагностика",
    "waiting_approval": "Ожидает согласования",
    "waiting_parts": "Ожидает запчасти",
    "in_repair": "В ремонте",
    "ready": "Готова к выдаче",
    "issued": "Выдана",
    "cancelled": "Отменена",
}

TERMINAL = {"issued", "cancelled"}

TRANSITIONS = {
    "new": {"diagnostics", "cancelled"},
    "diagnostics": {"waiting_approval", "in_repair", "cancelled"},
    "waiting_approval": {"waiting_parts", "in_repair", "cancelled"},
    "waiting_parts": {"in_repair", "cancelled"},
    "in_repair": {"ready", "waiting_parts", "cancelled"},
    "ready": {"issued", "in_repair"},
    "issued": set(),
    "cancelled": set(),
}

DEVICE_TYPES = [
    "ноутбук", "компьютер", "смартфон", "планшет", "монитор", "принтер",
    "стиральная машина", "холодильник", "телевизор", "микроволновая печь",
    "пылесос", "прочее",
]


def can_transition(old: str, new: str) -> bool:
    return new in TRANSITIONS.get(old, set())


# Нормативный срок выполнения заявки (SLA), календарных дней, по приоритету
SLA_DAYS = {"high": 3, "normal": 7, "low": 14}

# Условие SQL: заявка не закрыта и превысила SLA (алиас таблицы заявок — r)
OVERDUE_SQL = (
    "(r.status NOT IN ('issued','cancelled') AND julianday('now') - julianday(r.created_at) > "
    "CASE r.priority WHEN 'high' THEN %d WHEN 'normal' THEN %d ELSE %d END)"
    % (SLA_DAYS["high"], SLA_DAYS["normal"], SLA_DAYS["low"])
)
