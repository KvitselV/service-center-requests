"""Запускает As-Is модель и To-Be скрипт на одном наборе данных, сохраняет results.json."""
import csv
import json
import os
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import asis_model  # noqa: E402
import gen_data  # noqa: E402
import tobe  # noqa: E402
from app.importer import EMAIL_RE, normalize_phone, parse_date  # noqa: E402
from app.workflow import DEVICE_TYPES  # noqa: E402


def count_defects(path):
    """Эталонный подсчёт дефектов в исходном файле (ground truth)."""
    d = dict(empty=0, email=0, phone=0, device=0, date=0, dup=0)
    fmt_fixes = 0
    seen = set()
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = tuple(row.values())
            if key in seen:
                d["dup"] += 1
                continue
            seen.add(key)
            if any(not (v or "").strip() for v in row.values()):
                d["empty"] += 1
                continue
            if not EMAIL_RE.match(row["client_email"]):
                d["email"] += 1; continue
            if not normalize_phone(row["client_phone"]):
                d["phone"] += 1; continue
            if row["device_type"].lower() not in DEVICE_TYPES:
                d["device"] += 1; continue
            if not parse_date(row["created_at"]):
                d["date"] += 1; continue
            # вручную правим телефон и дату (регистр имени/типа Excel делает формулой)
            fmt_fixes += (row["client_phone"] != normalize_phone(row["client_phone"])) \
                + (not row["created_at"][:4].isdigit() or "-" not in row["created_at"])
    return d, fmt_fixes


def main():
    src = gen_data.generate(os.path.join(HERE, "data", "requests_dirty.csv"))
    dst = os.path.join(HERE, "data", "requests_clean.csv")
    defects, fixes = count_defects(src)
    with open(src, encoding="utf-8") as f:
        n_rows = sum(1 for _ in f) - 1
    asis = asis_model.simulate(n_rows, fixes, defects)

    times, walls = [], []
    for _ in range(50):
        res, dt = tobe.run(src, dst)
        times.append(dt)
    for _ in range(5):  # полное время запуска скрипта «с нуля», включая старт интерпретатора
        t0 = time.perf_counter()
        subprocess.run([sys.executable, os.path.join(HERE, "tobe.py"), src, dst], check=True, capture_output=True)
        walls.append(time.perf_counter() - t0)
    tobe_sec = statistics.median(walls)
    compute_sec = statistics.median(times)
    out = {
        "n_rows": n_rows, "defects": defects, "format_fixes": fixes,
        "asis": {"total_sec": asis["total_sec"], "errors": asis["errors"], "manual_ops": asis["manual_ops"],
                 "steps": asis["steps"]},
        "tobe": {"total_sec": tobe_sec, "compute_sec": compute_sec, "errors": 0, "manual_ops": 0,
                 "valid": len(res.valid), "rejected": len(res.errors), "duplicates": res.duplicates,
                 "errors_list": res.errors},
        "speedup": asis["total_sec"] / tobe_sec,
    }
    # стадийные замеры To-Be для VSM
    text = open(src, encoding="utf-8").read()
    stages = {}
    t = time.perf_counter(); text = open(src, encoding="utf-8").read(); stages["Загрузка данных"] = time.perf_counter() - t
    t = time.perf_counter(); r = tobe.process_csv(text); stages["Очистка и валидация (парсинг, нормализация, дедупликация)"] = time.perf_counter() - t
    t = time.perf_counter()
    assert len(r.valid) == len({tuple(x.values()) for x in r.valid}); stages["Автоконтроль (assert)"] = time.perf_counter() - t
    t = time.perf_counter(); tobe.run(src, dst); stages["Сохранение результата и отчёта об отклонённых"] = time.perf_counter() - t
    out["tobe"]["stages"] = stages
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps({k: out[k] for k in ("n_rows", "defects", "format_fixes", "speedup")}, ensure_ascii=False))
    print("As-Is:", asis["total_sec"], "сек, ошибок", asis["errors"], "| To-Be:", f"{tobe_sec:.2f} с (обработка {compute_sec * 1000:.1f} мс)",
          "принято", len(res.valid), "отклонено", len(res.errors), "дубликатов", res.duplicates)


if __name__ == "__main__":
    main()
