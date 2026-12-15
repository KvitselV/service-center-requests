"""Генератор «грязного» CSV с заявками для ЛР №2 (детерминированный, seed=2026)."""
import csv
import os
import random

DEVICES = [("Ноутбук", "Lenovo IdeaPad 3"), ("Смартфон", "Samsung Galaxy A52"), ("Стиральная машина", "Bosch WAN2416"),
           ("Принтер", "HP LaserJet 1018"), ("Телевизор", "LG 43UM7300"), ("Холодильник", "Atlant XM-4421"),
           ("Планшет", "Huawei MatePad"), ("Монитор", "Dell U2419H"), ("Пылесос", "Dyson V8"), ("Компьютер", "Сборка i5")]
PROBLEMS = ["Не включается", "Не заряжается", "Шумит при работе", "Разбит экран", "Не печатает", "Течёт вода",
            "Перегревается", "Нет изображения", "Не определяется диск", "Не морозит"]
NAMES = ["иван петров", "Мария Сидорова", "ПАВЕЛ ИВАНОВ", "ольга кузнецова", "Дмитрий Орлов", "анна смирнова",
         "Сергей Волков", "елена морозова", "Андрей Лебедев", "Наталья Зайцева", "Игорь Попов", "ирина фёдорова"]

FIELDS = ["client_name", "client_email", "client_phone", "device_type", "brand_model", "serial", "problem", "created_at"]
N_ROWS = 30


def generate(path: str, seed: int = 2026):
    rnd = random.Random(seed)
    rows = []
    for i in range(N_ROWS):
        name = rnd.choice(NAMES)
        dev, model = rnd.choice(DEVICES)
        latin = "ivpmsoakdnez"[i % 12]
        d = rnd.randint(1, 28)
        phone_digits = f"9{rnd.randint(10, 99)}{rnd.randint(1000000, 9999999)}"
        fmt = rnd.choice(["8{0}", "+7 ({1}) {2}-{3}-{4}", "7{0}", "8 {1} {2}-{3}-{4}"])
        phone = fmt.format(phone_digits, phone_digits[:3], phone_digits[3:6], phone_digits[6:8], phone_digits[8:10])
        rows.append({
            "client_name": name, "client_email": f"{latin}{i}.user@mail.ru", "client_phone": phone,
            "device_type": rnd.choice([dev, dev.lower()]), "brand_model": model, "serial": f"SN{rnd.randint(10000, 99999)}",
            "problem": rnd.choice(PROBLEMS),
            "created_at": rnd.choice([f"2026-11-{d:02d}", f"{d:02d}.11.2026", f"{d:02d}/11/2026"]),
        })
    # внедряем дефекты (позиции фиксированы)
    rows[2]["client_email"] = ""                      # пустое поле
    rows[5]["problem"] = ""                           # пустое поле
    rows[7]["client_email"] = "petrov@@mail"          # некорректный email
    rows[11]["client_email"] = "no-at-sign.ru"        # некорректный email
    rows[13]["client_phone"] = "12345"                # некорректный телефон
    rows[17]["device_type"] = "Утюг-робот"            # неизвестный тип
    rows[19]["created_at"] = "31.02.2026"             # некорректная дата
    rows[23]["created_at"] = "вчера"                  # некорректная дата
    # дубликаты (полные копии)
    for src in (1, 9, 15, 21):
        rows.append(dict(rows[src]))
    rnd.shuffle(rows)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    return path


if __name__ == "__main__":
    print(generate(os.path.join(os.path.dirname(__file__), "data", "requests_dirty.csv")))
