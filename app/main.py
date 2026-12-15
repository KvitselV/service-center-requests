"""REST API информационной системы управления заявками сервисного центра."""
from __future__ import annotations

import csv
import io
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import __version__, db
from .importer import EMAIL_RE, normalize_phone, process_csv
from .security import hash_password, new_token, verify_password
from .workflow import (DEVICE_TYPES, OVERDUE_SQL, SLA_DAYS, STATUSES, TERMINAL, TRANSITIONS,
                       can_transition)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Сервисный центр: управление заявками", version=__version__, lifespan=lifespan)
TOKEN_TTL_HOURS = int(os.environ.get("SC_TOKEN_TTL_HOURS", "12"))
STATIC = os.path.join(os.path.dirname(__file__), "static")


# ---------- схемы ----------
class RegisterIn(BaseModel):
    email: str
    name: str = Field(min_length=2, max_length=100)
    phone: str = ""
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("некорректный email")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class RequestIn(BaseModel):
    device_type: str
    brand_model: str = Field(min_length=2, max_length=120)
    serial: str = ""
    problem: str = Field(min_length=5, max_length=2000)
    priority: Literal["low", "normal", "high"] = "normal"
    client_email: str | None = None  # только для менеджера


class StatusIn(BaseModel):
    status: str
    comment: str = ""


class AssignIn(BaseModel):
    master_id: int


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class PartIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    qty: int = Field(gt=0, le=1000)
    price: float = Field(ge=0)


class EstimateIn(BaseModel):
    estimate_cost: float = Field(ge=0)


class ImportIn(BaseModel):
    csv: str
    dry_run: bool = False


class StaffIn(BaseModel):
    email: str
    name: str
    password: str = Field(min_length=8)
    role: Literal["master", "manager"]


# ---------- авторизация ----------
def current_user(authorization: str = Header(default="")) -> dict:
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(401, "Требуется авторизация")
    with db.session() as c:
        row = c.execute(
            """SELECT u.* FROM tokens t JOIN users u ON u.id=t.user_id
               WHERE t.token=? AND t.created_at > datetime('now', ?)""",
            (token, f"-{TOKEN_TTL_HOURS} hours"),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Недействительный токен")
    return dict(row)


def staff_only(user: dict = Depends(current_user)) -> dict:
    if user["role"] not in ("master", "manager"):
        raise HTTPException(403, "Недостаточно прав")
    return user


def manager_only(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "manager":
        raise HTTPException(403, "Только для менеджера")
    return user


def public_user(u: dict) -> dict:
    return {k: u[k] for k in ("id", "email", "name", "phone", "role")}


# ---------- вспомогательное ----------
def csv_safe(value):
    """Защита от CSV-инъекций: ячейки, начинающиеся с = + - @, экранируются апострофом."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value



def notify(c: sqlite3.Connection, user_id: int, request_id: int | None, message: str) -> None:
    c.execute("INSERT INTO notifications(user_id, request_id, message) VALUES (?,?,?)",
              (user_id, request_id, message))


def next_number(c: sqlite3.Connection) -> str:
    year = datetime.now().year
    n = c.execute("SELECT COUNT(*) FROM requests WHERE number LIKE ?", (f"SC-{year}-%",)).fetchone()[0]
    return f"SC-{year}-{n + 1:05d}"


def load_request(c: sqlite3.Connection, rid: int, user: dict) -> sqlite3.Row:
    row = c.execute(
        """SELECT r.*, cl.name AS client_name, cl.email AS client_email, cl.phone AS client_phone,
                  m.name AS master_name
           FROM requests r JOIN users cl ON cl.id=r.client_id
           LEFT JOIN users m ON m.id=r.master_id WHERE r.id=?""", (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "Заявка не найдена")
    if user["role"] == "client" and row["client_id"] != user["id"]:
        raise HTTPException(403, "Нет доступа к чужой заявке")
    if user["role"] == "master" and row["master_id"] not in (None, user["id"]):
        raise HTTPException(403, "Заявка назначена другому мастеру")
    return row


def insert_request(c, client_id: int, data: dict, created_at: str | None = None) -> int:
    number = next_number(c)
    cur = c.execute(
        """INSERT INTO requests(number, client_id, device_type, brand_model, serial, problem, priority,
                                created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,COALESCE(?, datetime('now')),COALESCE(?, datetime('now')))""",
        (number, client_id, data["device_type"], data["brand_model"], data.get("serial", ""),
         data["problem"], data.get("priority", "normal"), created_at, created_at))
    rid = cur.lastrowid
    c.execute("INSERT INTO history(request_id, old_status, new_status, author_id, comment) VALUES (?,?,?,?,?)",
              (rid, None, "new", client_id, "Заявка создана"))
    return rid


# ---------- аккаунты ----------
@app.post("/api/register", status_code=201)
def register(data: RegisterIn):
    with db.session() as c:
        if c.execute("SELECT 1 FROM users WHERE email=?", (data.email,)).fetchone():
            raise HTTPException(409, "Пользователь с таким email уже существует")
        phone = normalize_phone(data.phone) if data.phone else ""
        if data.phone and not phone:
            raise HTTPException(422, "Некорректный телефон")
        cur = c.execute("INSERT INTO users(email,name,phone,password_hash,role) VALUES (?,?,?,?, 'client')",
                        (data.email, data.name.strip(), phone, hash_password(data.password)))
        return {"id": cur.lastrowid, "email": data.email}


@app.post("/api/login")
def login(data: LoginIn):
    with db.session() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (data.email.strip().lower(),)).fetchone()
        if not u or not verify_password(data.password, u["password_hash"]):
            raise HTTPException(401, "Неверный email или пароль")
        token = new_token()
        c.execute("INSERT INTO tokens(token,user_id) VALUES (?,?)", (token, u["id"]))
        return {"token": token, "user": public_user(dict(u))}


@app.post("/api/logout")
def logout(authorization: str = Header(default=""), user: dict = Depends(current_user)):
    token = authorization.removeprefix("Bearer ").strip()
    with db.session() as c:
        c.execute("DELETE FROM tokens WHERE token=?", (token,))
    return {"ok": True}


@app.get("/api/me")
def me(user: dict = Depends(current_user)):
    return public_user(user)


@app.post("/api/staff", status_code=201)
def create_staff(data: StaffIn, _: dict = Depends(manager_only)):
    with db.session() as c:
        if c.execute("SELECT 1 FROM users WHERE email=?", (data.email.lower(),)).fetchone():
            raise HTTPException(409, "Email уже занят")
        cur = c.execute("INSERT INTO users(email,name,password_hash,role) VALUES (?,?,?,?)",
                        (data.email.lower(), data.name, hash_password(data.password), data.role))
        return {"id": cur.lastrowid}


@app.get("/api/masters")
def masters(_: dict = Depends(manager_only)):
    with db.session() as c:
        rows = c.execute(
            """SELECT u.id, u.name, u.email,
                      (SELECT COUNT(*) FROM requests r WHERE r.master_id=u.id
                         AND r.status NOT IN ('issued','cancelled')) AS active_requests
               FROM users u WHERE u.role='master' ORDER BY u.name""").fetchall()
        return [dict(r) for r in rows]


# ---------- заявки ----------
@app.get("/api/meta")
def meta():
    return {"statuses": STATUSES, "device_types": DEVICE_TYPES,
            "transitions": {k: sorted(v) for k, v in TRANSITIONS.items()}}


@app.post("/api/requests", status_code=201)
def create_request(data: RequestIn, user: dict = Depends(current_user)):
    if data.device_type.lower() not in DEVICE_TYPES:
        raise HTTPException(422, "Неизвестный тип устройства")
    d = data.model_dump()
    d["device_type"] = data.device_type.lower()
    with db.session() as c:
        client_id = user["id"]
        if user["role"] != "client":
            if user["role"] != "manager" or not data.client_email:
                raise HTTPException(403, "Заявку от имени клиента может создать менеджер (укажите client_email)")
            cl = c.execute("SELECT id FROM users WHERE email=? AND role='client'",
                           (data.client_email.lower(),)).fetchone()
            if not cl:
                raise HTTPException(404, "Клиент не найден")
            client_id = cl["id"]
        rid = insert_request(c, client_id, d)
        number = c.execute("SELECT number FROM requests WHERE id=?", (rid,)).fetchone()[0]
        for m in c.execute("SELECT id FROM users WHERE role='manager'").fetchall():
            notify(c, m["id"], rid, f"Новая заявка {number}")
        notify(c, client_id, rid, f"Ваша заявка {number} принята")
        return {"id": rid, "number": number, "status": "new"}


@app.get("/api/requests")
def list_requests(status: str | None = None, q: str | None = None, master_id: int | None = None,
                  overdue: bool = False, limit: int = Query(100, le=500), offset: int = 0,
                  user: dict = Depends(current_user)):
    sql = """SELECT r.id, r.number, r.device_type, r.brand_model, r.status, r.priority, r.created_at,
                    r.estimate_cost, r.final_cost, cl.name AS client_name, m.name AS master_name
             FROM requests r JOIN users cl ON cl.id=r.client_id LEFT JOIN users m ON m.id=r.master_id
             WHERE 1=1"""
    args: list = []
    if user["role"] == "client":
        sql += " AND r.client_id=?"; args.append(user["id"])
    elif user["role"] == "master":
        sql += " AND (r.master_id=? OR r.master_id IS NULL)"; args.append(user["id"])
    if status:
        if status not in STATUSES:
            raise HTTPException(422, "Неизвестный статус")
        sql += " AND r.status=?"; args.append(status)
    if master_id and user["role"] == "manager":
        sql += " AND r.master_id=?"; args.append(master_id)
    if overdue:
        sql += f" AND {OVERDUE_SQL}"
    if q:
        like = f"%{q.lower()}%"
        sql += " AND (lower(r.number) LIKE ? OR lower(r.brand_model) LIKE ? OR lower(cl.name) LIKE ? OR lower(r.problem) LIKE ?)"
        args += [like] * 4
    sql += " ORDER BY r.id DESC LIMIT ? OFFSET ?"
    args += [limit, offset]
    with db.session() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


@app.get("/api/requests/{rid}")
def get_request(rid: int, user: dict = Depends(current_user)):
    with db.session() as c:
        r = dict(load_request(c, rid, user))
        r["history"] = [dict(x) for x in c.execute(
            """SELECT h.*, u.name AS author FROM history h JOIN users u ON u.id=h.author_id
               WHERE request_id=? ORDER BY h.id""", (rid,))]
        r["comments"] = [dict(x) for x in c.execute(
            """SELECT cm.*, u.name AS author FROM comments cm JOIN users u ON u.id=cm.author_id
               WHERE request_id=? ORDER BY cm.id""", (rid,))]
        r["parts"] = [dict(x) for x in c.execute("SELECT * FROM parts WHERE request_id=?", (rid,))]
        r["parts_total"] = sum(p["qty"] * p["price"] for p in r["parts"])
        r["allowed_transitions"] = sorted(
            TRANSITIONS[r["status"]])
        return r


@app.post("/api/requests/{rid}/status")
def change_status(rid: int, data: StatusIn, user: dict = Depends(current_user)):
    if data.status not in STATUSES:
        raise HTTPException(422, "Неизвестный статус")
    with db.session() as c:
        r = load_request(c, rid, user)
        if user["role"] == "client":
            if not (data.status == "cancelled" and r["status"] == "new"):
                raise HTTPException(403, "Клиент может отменить только новую заявку")
        elif user["role"] == "master" and r["master_id"] != user["id"]:
            raise HTTPException(403, "Сначала заявка должна быть назначена вам")
        if not can_transition(r["status"], data.status):
            raise HTTPException(409, f"Переход «{STATUSES[r['status']]}» → «{STATUSES[data.status]}» недопустим")
        if data.status == "ready":
            total = c.execute("SELECT COALESCE(SUM(qty*price),0) FROM parts WHERE request_id=?", (rid,)).fetchone()[0]
            final = r["final_cost"] if r["final_cost"] is not None else (r["estimate_cost"] or 0) + total
            c.execute("UPDATE requests SET final_cost=? WHERE id=?", (final, rid))
        closed = "datetime('now')" if data.status in TERMINAL else "NULL"
        c.execute(f"UPDATE requests SET status=?, updated_at=datetime('now'), closed_at={closed} WHERE id=?",
                  (data.status, rid))
        c.execute("INSERT INTO history(request_id, old_status, new_status, author_id, comment) VALUES (?,?,?,?,?)",
                  (rid, r["status"], data.status, user["id"], data.comment))
        notify(c, r["client_id"], rid,
               f"Заявка {r['number']}: статус изменён на «{STATUSES[data.status]}»")
        return {"id": rid, "status": data.status}


@app.post("/api/requests/{rid}/assign")
def assign(rid: int, data: AssignIn, user: dict = Depends(manager_only)):
    with db.session() as c:
        r = load_request(c, rid, user)
        if r["status"] in TERMINAL:
            raise HTTPException(409, "Заявка закрыта")
        m = c.execute("SELECT id, name FROM users WHERE id=? AND role='master'", (data.master_id,)).fetchone()
        if not m:
            raise HTTPException(404, "Мастер не найден")
        c.execute("UPDATE requests SET master_id=?, updated_at=datetime('now') WHERE id=?", (m["id"], rid))
        notify(c, m["id"], rid, f"Вам назначена заявка {r['number']}")
        notify(c, r["client_id"], rid, f"По заявке {r['number']} назначен мастер {m['name']}")
        return {"id": rid, "master_id": m["id"]}


@app.post("/api/requests/{rid}/take")
def take(rid: int, user: dict = Depends(staff_only)):
    """Мастер берёт свободную заявку в работу."""
    if user["role"] != "master":
        raise HTTPException(403, "Только для мастера")
    with db.session() as c:
        r = load_request(c, rid, user)
        if r["master_id"] is not None:
            raise HTTPException(409, "Заявка уже назначена")
        c.execute("UPDATE requests SET master_id=?, updated_at=datetime('now') WHERE id=?", (user["id"], rid))
        return {"id": rid, "master_id": user["id"]}


@app.post("/api/requests/{rid}/estimate")
def set_estimate(rid: int, data: EstimateIn, user: dict = Depends(staff_only)):
    with db.session() as c:
        r = load_request(c, rid, user)
        if r["status"] in TERMINAL:
            raise HTTPException(409, "Заявка закрыта")
        c.execute("UPDATE requests SET estimate_cost=?, updated_at=datetime('now') WHERE id=?",
                  (data.estimate_cost, rid))
        notify(c, r["client_id"], rid, f"По заявке {r['number']} оценка ремонта: {data.estimate_cost:.2f} ₽")
        return {"id": rid, "estimate_cost": data.estimate_cost}


@app.post("/api/requests/{rid}/comments", status_code=201)
def add_comment(rid: int, data: CommentIn, user: dict = Depends(current_user)):
    with db.session() as c:
        load_request(c, rid, user)
        cur = c.execute("INSERT INTO comments(request_id, author_id, text) VALUES (?,?,?)",
                        (rid, user["id"], data.text.strip()))
        return {"id": cur.lastrowid}


@app.post("/api/requests/{rid}/parts", status_code=201)
def add_part(rid: int, data: PartIn, user: dict = Depends(staff_only)):
    with db.session() as c:
        r = load_request(c, rid, user)
        if r["status"] in TERMINAL:
            raise HTTPException(409, "Заявка закрыта")
        cur = c.execute("INSERT INTO parts(request_id,name,qty,price) VALUES (?,?,?,?)",
                        (rid, data.name, data.qty, data.price))
        return {"id": cur.lastrowid}


# ---------- уведомления ----------
@app.get("/api/notifications")
def notifications(user: dict = Depends(current_user)):
    with db.session() as c:
        rows = c.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 100",
                         (user["id"],)).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/notifications/read")
def read_notifications(user: dict = Depends(current_user)):
    with db.session() as c:
        c.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (user["id"],))
        return {"ok": True}


# ---------- отчёты и импорт ----------
@app.get("/api/stats")
def stats(_: dict = Depends(manager_only)):
    with db.session() as c:
        by_status = {r["status"]: r["n"] for r in c.execute(
            "SELECT status, COUNT(*) n FROM requests GROUP BY status")}
        by_device = [dict(r) for r in c.execute(
            "SELECT device_type, COUNT(*) n FROM requests GROUP BY device_type ORDER BY n DESC")]
        by_master = [dict(r) for r in c.execute(
            """SELECT u.name, COUNT(r.id) AS total,
                      SUM(CASE WHEN r.status='issued' THEN 1 ELSE 0 END) AS done,
                      COALESCE(SUM(CASE WHEN r.status='issued' THEN r.final_cost END),0) AS revenue
               FROM users u LEFT JOIN requests r ON r.master_id=u.id WHERE u.role='master' GROUP BY u.id""")]
        avg_days = c.execute(
            """SELECT AVG(julianday(closed_at)-julianday(created_at)) FROM requests
               WHERE status='issued' AND closed_at IS NOT NULL""").fetchone()[0]
        revenue = c.execute("SELECT COALESCE(SUM(final_cost),0) FROM requests WHERE status='issued'").fetchone()[0]
        total = c.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        overdue = c.execute(f"SELECT COUNT(*) FROM requests r WHERE {OVERDUE_SQL}").fetchone()[0]
        return {"total": total, "overdue": overdue, "sla_days": SLA_DAYS, "by_status": by_status, "by_device": by_device, "by_master": by_master,
                "avg_repair_days": round(avg_days, 2) if avg_days is not None else None,
                "revenue": revenue}


@app.get("/api/export.csv", response_class=PlainTextResponse)
def export_csv(_: dict = Depends(manager_only)):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["number", "created_at", "client", "device_type", "brand_model", "status", "master", "final_cost"])
    with db.session() as c:
        for r in c.execute(
            """SELECT r.number, r.created_at, cl.name cn, r.device_type, r.brand_model, r.status,
                      COALESCE(m.name,'') mn, COALESCE(r.final_cost,'') fc
               FROM requests r JOIN users cl ON cl.id=r.client_id LEFT JOIN users m ON m.id=r.master_id
               ORDER BY r.id"""):
            w.writerow([csv_safe(v) for v in (r["number"], r["created_at"], r["cn"], r["device_type"],
                                              r["brand_model"], STATUSES[r["status"]], r["mn"], r["fc"])])
    return PlainTextResponse(buf.getvalue(), media_type="text/csv; charset=utf-8")


@app.post("/api/import")
def import_requests(data: ImportIn, user: dict = Depends(manager_only)):
    res = process_csv(data.csv)
    created = 0
    if not data.dry_run:
        with db.session() as c:
            for row in res.valid:
                cl = c.execute("SELECT id FROM users WHERE email=?", (row["client_email"],)).fetchone()
                if cl:
                    client_id = cl["id"]
                else:
                    client_id = c.execute(
                        "INSERT INTO users(email,name,phone,password_hash,role) VALUES (?,?,?,?, 'client')",
                        (row["client_email"], row["client_name"], row["client_phone"],
                         hash_password(secrets.token_urlsafe(12)))).lastrowid
                insert_request(c, client_id, row, created_at=row["created_at"] + " 09:00:00")
                created += 1
    return {"total": res.total, "valid": len(res.valid), "duplicates": res.duplicates,
            "errors": [{"line": ln, "reason": why} for ln, why in res.errors], "created": created}


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC), name="static")
