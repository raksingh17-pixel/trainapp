import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import csv
from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.estimator import detect_type, estimate
from app.main import app


def test_estimator_monotonic_and_types():
    a = estimate("3A", "GNWL", "superfast", 5, 20)["p"]
    b = estimate("3A", "GNWL", "superfast", 60, 20)["p"]
    assert a > b
    assert estimate("3A", "TQWL", "superfast", 30, 20)["p"] < estimate("3A", "GNWL", "superfast", 30, 20)["p"]
    assert detect_type("12301 Howrah Rajdhani") == "rajdhani"
    assert estimate("SL", "GNWL", "mail", 0, 5)["p"] == 1.0


def test_full_flow():
    with TestClient(app) as c:
        assert "Waitlist Watch" in c.get("/").text
        assert c.get("/trains/search", params={"q": "rajdhani"}).json()
        r = c.post("/auth/request-otp", json={"phone": "9876543210"}).json()
        tok = c.post("/auth/verify", json={"phone": "9876543210", "otp": r["dev_otp"]}).json()["token"]
        h = {"Authorization": f"Bearer {tok}"}
        trip = c.post("/trips", headers=h, json={
            "train_number": "12301", "train_name": "Howrah-New Delhi Rajdhani Express",
            "journey_date": (date.today() + timedelta(days=10)).isoformat(),
            "cls": "3A", "quota": "GNWL", "wl_position": 22, "pnr": "1234567890"}).json()
        assert trip["train_type"] == "rajdhani" and 0 <= trip["estimate"]["p"] <= 1
        t2 = c.post(f"/trips/{trip['id']}/observations", headers=h, json={"wl_position": 9}).json()
        assert t2["outcome"] is None and t2["wl_position"] == 9 and t2["estimate"]["p"] > trip["estimate"]["p"]
        assert c.post(f"/trips/{trip['id']}/outcome", headers=h, json={"final_status": "confirmed"}).status_code == 200
        assert c.get("/trips").status_code == 401
        c.post("/me/consent", headers=h, json={"granted": True})
        from scripts.export_training_data import main
        main("test.csv")
        rows = list(csv.reader(open("test.csv")))
        assert len(rows) == 2 and "pnr" not in rows[0]
        assert c.delete("/me", headers=h).status_code == 204
        assert c.get("/trips", headers=h).status_code == 401


def teardown_module():
    for f in ("test.db", "test.csv"):
        if os.path.exists(f):
            os.remove(f)
