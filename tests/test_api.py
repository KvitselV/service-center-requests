import os
import tempfile

import pytest
from fastapi.testclient import TestClient

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["SC_DB"] = _tmp.name

from app import db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(scope="module")
def client():
    db.DB_PATH = _tmp.name
    seed()
    with TestClient(app) as c:
        yield c


def login(client, email, pwd):
    r = client.post("/api/login", json={"email": email, "password": pwd})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_register_and_duplicate(client):
    body = {"email": "new@x.ru", "name": "Новый Клиент", "phone": "8 (900) 123-45-67", "password": "password1"}
    assert client.post("/api/register", json=body).status_code == 201
    assert client.post("/api/register", json=body).status_code == 409


def test_register_bad_email_and_weak_password(client):
    assert client.post("/api/register", json={"email": "bad", "name": "Ab", "password": "password1"}).status_code == 422
    assert client.post("/api/register", json={"email": "a@b.ru", "name": "Ab", "password": "123"}).status_code == 422


def test_login_wrong_password(client):
    r = client.post("/api/login", json={"email": "client@sc.local", "password": "nope"})
    assert r.status_code == 401


def test_full_lifecycle(client):
    cl = login(client, "client@sc.local", "client123")
    mg = login(client, "manager@sc.local", "manager123")
    ms = login(client, "master1@sc.local", "master123")

    r = client.post("/api/requests", headers=cl, json={
        "device_type": "ноутбук", "brand_model": "Lenovo IdeaPad 3", "problem": "Не включается, нет зарядки"})
    assert r.status_code == 201
    rid = r.json()["id"]

    # клиент не может менять статус на диагностику
    assert client.post(f"/api/requests/{rid}/status", headers=cl, json={"status": "diagnostics"}).status_code == 403

    masters = client.get("/api/masters", headers=mg).json()
    mid = next(m["id"] for m in masters if m["email"] == "master1@sc.local")
    assert client.post(f"/api/requests/{rid}/assign", headers=mg, json={"master_id": mid}).status_code == 200

    # недопустимый переход
    assert client.post(f"/api/requests/{rid}/status", headers=ms, json={"status": "issued"}).status_code == 409

    for st in ("diagnostics", "in_repair"):
        assert client.post(f"/api/requests/{rid}/status", headers=ms, json={"status": st}).status_code == 200
    assert client.post(f"/api/requests/{rid}/estimate", headers=ms, json={"estimate_cost": 1500}).status_code == 200
    assert client.post(f"/api/requests/{rid}/parts", headers=ms,
                       json={"name": "Блок питания", "qty": 1, "price": 2500}).status_code == 201
    for st in ("ready", "issued"):
        assert client.post(f"/api/requests/{rid}/status", headers=ms, json={"status": st}).status_code == 200

    d = client.get(f"/api/requests/{rid}", headers=cl).json()
    assert d["status"] == "issued" and d["final_cost"] == 4000 and d["closed_at"]
    assert [h["new_status"] for h in d["history"]] == ["new", "diagnostics", "in_repair", "ready", "issued"]
    assert any("Выдана" in n["message"] for n in client.get("/api/notifications", headers=cl).json())

    st = client.get("/api/stats", headers=mg).json()
    assert st["by_status"]["issued"] >= 1 and st["revenue"] >= 4000


def test_client_sees_only_own_requests(client):
    other = {"email": "other@x.ru", "name": "Другой Клиент", "password": "password1"}
    client.post("/api/register", json=other)
    h_other = login(client, "other@x.ru", "password1")
    h_cl = login(client, "client@sc.local", "client123")
    rid = client.post("/api/requests", headers=h_cl, json={
        "device_type": "принтер", "brand_model": "HP LaserJet", "problem": "Застревает бумага"}).json()["id"]
    assert client.get(f"/api/requests/{rid}", headers=h_other).status_code == 403
    assert all(r["id"] != rid for r in client.get("/api/requests", headers=h_other).json())


def test_client_cancel_only_new(client):
    h = login(client, "client@sc.local", "client123")
    rid = client.post("/api/requests", headers=h, json={
        "device_type": "телевизор", "brand_model": "LG 43", "problem": "Нет изображения"}).json()["id"]
    assert client.post(f"/api/requests/{rid}/status", headers=h, json={"status": "cancelled"}).status_code == 200
    assert client.post(f"/api/requests/{rid}/status", headers=h, json={"status": "new"}).status_code == 403


def test_unknown_device_and_no_auth(client):
    h = login(client, "client@sc.local", "client123")
    assert client.post("/api/requests", headers=h, json={
        "device_type": "танк", "brand_model": "T-34", "problem": "Не заводится"}).status_code == 422
    assert client.get("/api/requests").status_code == 401


def test_import_csv(client):
    mg = login(client, "manager@sc.local", "manager123")
    csv_text = (
        "client_name,client_email,client_phone,device_type,brand_model,serial,problem,created_at\n"
        "иван петров,ivan@x.ru,8 900 111 22 33,Ноутбук,Acer Aspire,SN1,Не загружается ОС,2026-11-01\n"
        "иван петров,ivan@x.ru,8 900 111 22 33,Ноутбук,Acer Aspire,SN1,Не загружается ОС,2026-11-01\n"
        "bad,not-email,123,ноутбук,X,,Проблема,2026-11-01\n"
    )
    r = client.post("/api/import", headers=mg, json={"csv": csv_text}).json()
    assert r["total"] == 3 and r["valid"] == 1 and r["duplicates"] == 1 and len(r["errors"]) == 1
    assert r["created"] == 1
    assert client.get("/api/export.csv", headers=mg).status_code == 200


def test_import_forbidden_for_client(client):
    h = login(client, "client@sc.local", "client123")
    assert client.post("/api/import", headers=h, json={"csv": "a"}).status_code == 403


def test_export_escapes_formula_cells(client):
    cl = login(client, "client@sc.local", "client123")
    mg = login(client, "manager@sc.local", "manager123")
    client.post("/api/requests", headers=cl, json={
        "device_type": "ноутбук", "brand_model": "=HYPERLINK(\"http://evil\")", "problem": "Проверка экспорта"})
    text = client.get("/api/export.csv", headers=mg).text
    assert "'=HYPERLINK" in text
    assert ";=HYPERLINK" not in text


def test_logout_invalidates_token(client):
    h = login(client, "client@sc.local", "client123")
    assert client.get("/api/me", headers=h).status_code == 200
    assert client.post("/api/logout", headers=h).status_code == 200
    assert client.get("/api/me", headers=h).status_code == 401


def test_expired_token_rejected(client):
    h = login(client, "client@sc.local", "client123")
    token = h["Authorization"].split()[1]
    with db.session() as c:
        c.execute("UPDATE tokens SET created_at=datetime('now','-2 days') WHERE token=?", (token,))
    assert client.get("/api/me", headers=h).status_code == 401


def test_overdue_filter_and_stats(client):
    cl = login(client, "client@sc.local", "client123")
    mg = login(client, "manager@sc.local", "manager123")
    rid = client.post("/api/requests", headers=cl, json={
        "device_type": "принтер", "brand_model": "Canon MF3010", "problem": "Не берёт бумагу",
        "priority": "high"}).json()["id"]
    assert all(r["id"] != rid for r in client.get("/api/requests?overdue=true", headers=mg).json())
    with db.session() as c:
        c.execute("UPDATE requests SET created_at=datetime('now','-5 days') WHERE id=?", (rid,))
    assert any(r["id"] == rid for r in client.get("/api/requests?overdue=true", headers=mg).json())
    st = client.get("/api/stats", headers=mg).json()
    assert st["overdue"] >= 1 and st["sla_days"]["high"] == 3
