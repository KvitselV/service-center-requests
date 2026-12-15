"""To-Be: автоматическая подготовка CSV заявок (загрузка → очистка → валидация → сохранение).

Использует тот же модуль валидации, что и импорт в системе (app.importer).
Запуск: python lab2/tobe.py input.csv output_clean.csv
"""
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.importer import process_csv  # noqa: E402

FIELDS = ["client_name", "client_email", "client_phone", "device_type", "brand_model", "serial", "problem", "created_at"]


def run(src: str, dst: str):
    t0 = time.perf_counter()
    with open(src, encoding="utf-8") as f:
        text = f.read()
    res = process_csv(text)                                  # очистка + валидация + дедупликация
    assert len({(r["client_email"], r["device_type"], r["brand_model"], r["serial"], r["created_at"])
                for r in res.valid}) == len(res.valid), "остались дубликаты"   # автоконтроль
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(res.valid)
    with open(dst.replace(".csv", "_rejected.txt"), "w", encoding="utf-8") as f:
        for ln, why in res.errors:
            f.write(f"строка {ln}: {why}\n")
    return res, time.perf_counter() - t0


if __name__ == "__main__":
    res, dt = run(sys.argv[1], sys.argv[2])
    print(f"всего {res.total}, принято {len(res.valid)}, отклонено {len(res.errors)}, "
          f"дубликатов {res.duplicates}, время {dt * 1000:.1f} мс")
