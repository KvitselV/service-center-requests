"""Пакетный импорт заявок из CSV с автоматической валидацией.

Этот же модуль является To-Be решением лабораторной работы №2 (Lean IT).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime

from .workflow import DEVICE_TYPES

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
REQUIRED = ["client_name", "client_email", "client_phone", "device_type", "brand_model", "problem", "created_at"]


@dataclass
class ImportResult:
    valid: list[dict] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)  # (номер строки, причина)
    duplicates: int = 0
    total: int = 0


def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 11 and digits[0] in "78":
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    else:
        return None
    return "+" + digits


def parse_date(raw: str) -> str | None:
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw.strip(), fmt).strftime("%Y-%m-%d")
        except (ValueError, AttributeError):
            continue
    return None


def validate_row(row: dict) -> tuple[dict | None, str | None]:
    row = {k: (v or "").strip() for k, v in row.items() if k}
    for col in REQUIRED:
        if not row.get(col):
            return None, f"пустое поле «{col}»"
    if not EMAIL_RE.match(row["client_email"]):
        return None, "некорректный email"
    phone = normalize_phone(row["client_phone"])
    if not phone:
        return None, "некорректный телефон"
    dtype = row["device_type"].lower()
    if dtype not in DEVICE_TYPES:
        return None, f"неизвестный тип устройства «{row['device_type']}»"
    date = parse_date(row["created_at"])
    if not date:
        return None, "некорректная дата"
    return {
        "client_name": row["client_name"].title(),
        "client_email": row["client_email"].lower(),
        "client_phone": phone,
        "device_type": dtype,
        "brand_model": row["brand_model"],
        "serial": row.get("serial", ""),
        "problem": row["problem"],
        "created_at": date,
    }, None


def process_csv(text: str) -> ImportResult:
    res = ImportResult()
    reader = csv.DictReader(io.StringIO(text), delimiter=_detect_delimiter(text))
    seen: set[tuple] = set()
    for i, row in enumerate(reader, start=2):  # строка 1 — заголовок
        res.total += 1
        clean, err = validate_row(row)
        if err:
            res.errors.append((i, err))
            continue
        key = (clean["client_email"], clean["device_type"], clean["brand_model"].lower(),
               clean["serial"].lower(), clean["created_at"])
        if key in seen:
            res.duplicates += 1
            continue
        seen.add(key)
        res.valid.append(clean)
    return res


def _detect_delimiter(text: str) -> str:
    first = text.splitlines()[0] if text else ""
    return ";" if first.count(";") > first.count(",") else ","
