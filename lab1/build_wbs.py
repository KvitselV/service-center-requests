"""Генерация артефактов ЛР №1: wbs.md, wbs.xlsx, project_ms.csv, gantt.png."""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, os.path.dirname(__file__))
from wbs_data import PROJECT, RESOURCES, SHORT, SUMMARY, T, raci_row, schedule  # noqa: E402

OUT = os.path.dirname(__file__)


def wbs_tree_lines():
    ids = {t[0]: t[1] for t in T}
    nodes = dict(SUMMARY)
    nodes.update(ids)
    keys = sorted(nodes, key=lambda k: [int(x) for x in k.split(".")])
    lines = [f"1. {PROJECT} (Проект)"]
    for k in keys:
        depth = k.count(".")
        lines.append("    " * (depth - 1) + f"{k}. {nodes[k]}")
    return lines


def build():
    tasks, end = schedule()
    # --- markdown
    with open(os.path.join(OUT, "wbs.md"), "w", encoding="utf-8") as f:
        f.write("# WBS\n\n```\n" + "\n".join(wbs_tree_lines()) + "\n```\n")
        f.write(f"\nПакетов работ: {len(T)}. Длительность проекта: {end} рабочих дней.\n")

    # --- xlsx
    wb = Workbook()
    ws = wb.active
    ws.title = "WBS и график"
    head = ["ID", "Задача", "Длит., дн.", "Предшественники", "Исполнитель", "Начало", "Окончание", "Резерв, дн.", "Критическая"]
    ws.append(head)
    for t in tasks.values():
        ws.append([t["id"], t["name"], t["dur"], ", ".join(t["pred"]) or "—", SHORT[t["res"]],
                   t["start_date"], t["end_date"], t["slack"], "да" if t["critical"] else ""])
    ws2 = wb.create_sheet("RACI")
    ws2.append(["Задача"] + [SHORT[r] for r in RESOURCES])
    for t in T:
        row = raci_row(t)
        ws2.append([f"{t[0]} {t[1]}"] + [row[r] for r in RESOURCES])
    ws3 = wb.create_sheet("Ресурсы")
    ws3.append(["Роль", "Кол-во", "Загрузка, дн. (R)"])
    for r in RESOURCES:
        ws3.append([SHORT[r], 1, sum(t["dur"] for t in tasks.values() if t["res"] == r)])
    for sheet in wb.worksheets:
        for c in sheet[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in sheet.columns:
            width = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(60, width + 3)
    for row in ws.iter_rows(min_row=2):
        for cell in (row[5], row[6]):
            cell.number_format = "DD.MM.YYYY"
    wb.save(os.path.join(OUT, "wbs.xlsx"))

    # --- CSV для импорта в MS Project
    with open(os.path.join(OUT, "project_ms.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["ID", "Название задачи", "Длительность", "Предшественники", "Названия ресурсов"])
        for n, t in enumerate(tasks.values(), 1):
            w.writerow([n, f'{t["id"]} {t["name"]}', f'{t["dur"]} дн.',
                        ";".join(str(list(tasks).index(p) + 1) for p in t["pred"]), SHORT[t["res"]]])

    # --- Гант
    fig, ax = plt.subplots(figsize=(12, 9))
    items = list(tasks.values())
    for i, t in enumerate(items):
        ax.barh(i, t["dur"], left=t["es"], color="#c0392b" if t["critical"] else "#3b82c4", edgecolor="white")
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([f'{t["id"]} {t["name"][:42]}' for t in items], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("Рабочие дни от начала проекта")
    ax.set_title("Диаграмма Ганта (красным — критический путь)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "gantt.png"), dpi=150)
    print(f"Задач: {len(T)}, длительность: {end} дн., критических: {sum(t['critical'] for t in items)}")


if __name__ == "__main__":
    build()
