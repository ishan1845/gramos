import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import db
import main
import rules


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_gramos.db")
    monkeypatch.setattr(db, "DB_PATH", test_db)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    db.init_db()
    yield


def test_stage1_full_text_flow():
    client = TestClient(main.app)

    r = client.post(
        "/api/speak",
        json={
            "text": "My name is Ramesh, village Rampur, ward 3. No water in tap.",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["offline_mode"] is True
    assert data["question"] is None
    case = data["case"]
    assert case["id"] == "GR-0001"
    assert case["department"] == "Water"
    assert case["status"] == "Ready to Submit"

    r2 = client.post(f"/api/cases/{case['id']}/confirm", json={"confirm": True})
    assert r2.status_code == 200
    assert r2.json()["case"]["status"] == "Submitted"

    r3 = client.post(f"/api/cases/{case['id']}/officer/accept")
    assert r3.status_code == 200
    assert r3.json()["case"]["status"] == "In Progress"

    r4 = client.post(f"/api/cases/{case['id']}/officer/resolve")
    assert r4.status_code == 200
    assert r4.json()["case"]["status"] == "Resolved"

    r5 = client.post(f"/api/cases/{case['id']}/feedback", json={"fixed": True})
    assert r5.status_code == 200
    assert r5.json()["case"]["status"] == "Closed"


def test_submit_without_confirm_refused():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Asha, village Anand, ward 2. Street light off.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    r2 = client.post(f"/api/cases/{cid}/confirm", json={"confirm": False})
    assert r2.status_code == 400
    assert "confirmation" in r2.json()["detail"].lower()
    assert client.get(f"/api/cases/{cid}").json()["case"]["status"] == "Ready to Submit"


def test_missing_ward_asks_question_and_accepts_gujarati_digits():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "મારું નામ કમલેશ, ગામ મોરબી. પાણી આવતું નથી.", "lang": "gu"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["case"]["status"] == "Details Needed"
    assert data["question"] is not None
    assert "વોર્ડ" in data["question"]

    cid = data["case"]["id"]
    r2 = client.post(
        "/api/speak",
        json={"text": "૩", "lang": "gu", "case_id": cid},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["question"] is None
    assert d2["case"]["ward"] == "3"
    assert d2["case"]["status"] == "Ready to Submit"


def test_skip_3_days_escalates_water_case_exactly_once():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Meena, village Kheda, ward 1. No water supply.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    client.post(f"/api/cases/{cid}/confirm", json={"confirm": True})

    # Skip 3 days (Water deadline is 2 days)
    s1 = client.post("/api/clock/skip", json={"days": 3})
    assert s1.status_code == 200
    c1 = s1.json()["cases"][0]
    assert c1["status"] == "Escalated"
    assert c1["escalation_level"] == 1

    # Calling /api/cases again must NOT escalate a second time
    g1 = client.get(f"/api/cases/{cid}").json()["case"]
    assert g1["escalation_level"] == 1

    logs = client.get("/api/agent-log").json()["logs"]
    escalate_logs = [l for l in logs if l["case_id"] == cid and l["action"] == "escalate"]
    assert len(escalate_logs) == 1

    # Officer can resolve an Escalated case
    r_res = client.post(f"/api/cases/{cid}/officer/resolve")
    assert r_res.status_code == 200
    assert r_res.json()["case"]["status"] == "Resolved"


def test_not_fixed_reopens_with_high_priority():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Dev, village Patan, ward 4. Road pothole.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    client.post(f"/api/cases/{cid}/confirm", json={"confirm": True})
    client.post(f"/api/cases/{cid}/officer/resolve")

    r_reopen = client.post(f"/api/cases/{cid}/feedback", json={"fixed": False})
    assert r_reopen.status_code == 200
    c = r_reopen.json()["case"]
    assert c["status"] == "In Progress"
    assert c["priority"] == "High"


def test_aadhaar_like_numbers_are_masked():
    assert "XXXX-XXXX-XXXX" in rules.mask_sensitive("My id is 1234 5678 9012 please help")
    assert "XXXX-XXXX-XXXX" in rules.mask_sensitive("Aadhaar 123456789012")
    assert "XXXX-XXXX-XXXX" in rules.mask_sensitive("નંબર ૧૨૩૪ ૫૬૭૮ ૯૦૧૨ છે")

    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={
            "text": "My name is Ravi, village Bhuj, ward 5. Garbage issue 1234 5678 9012.",
            "lang": "en",
        },
    )
    c = r.json()["case"]
    assert "1234" not in c["problem"]
    assert "9012" not in c["problem_original"]
    assert "XXXX-XXXX-XXXX" in c["problem"]


def test_department_correction_logged():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Sita, village Surat, ward 2. Problem near pole.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    r2 = client.post(
        f"/api/cases/{cid}/department",
        json={"department": "Electricity", "actor": "user"},
    )
    assert r2.status_code == 200
    assert r2.json()["case"]["department"] == "Electricity"
    logs = client.get("/api/agent-log").json()["logs"]
    assert any(l["case_id"] == cid and l["action"] == "change_department" for l in logs)


def test_transcribe_endpoint_offline_and_typing_still_works():
    client = TestClient(main.app)
    # Minimal 16kHz mono WAV header + 2 bytes of silence
    wav_header = b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x02\x00\x00\x00\x00\x00"
    r = client.post(
        "/api/transcribe",
        files={"file": ("test.wav", wav_header, "audio/wav")},
        data={"lang": "en"},
    )
    assert r.status_code == 200
    assert r.json()["offline_mode"] is True
    assert r.json()["text"] == ""


def test_reset_demo_data():
    client = TestClient(main.app)
    client.post(
        "/api/speak",
        json={"text": "My name is Ramesh, village Rampur, ward 3. No water.", "lang": "en"},
    )
    client.post("/api/clock/skip", json={"days": 3})
    assert len(client.get("/api/cases").json()["cases"]) == 1

    r = client.post("/api/reset")
    assert r.status_code == 200
    assert client.get("/api/cases").json()["cases"] == []
    assert client.get("/api/agent-log").json()["logs"] == []
    assert client.get("/api/health").json()["day_offset"] == 0


def test_two_level_escalation_taluka_then_district():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Meena, village Kheda, ward 1. No water supply.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    client.post(f"/api/cases/{cid}/confirm", json={"confirm": True})

    # First overdue -> Level 1 Taluka officer
    s1 = client.post("/api/clock/skip", json={"days": 3})
    c1 = s1.json()["cases"][0]
    assert c1["status"] == "Escalated"
    assert c1["escalation_level"] == 1
    assert c1["escalation_target"] == "Taluka officer"

    # Second overdue -> Level 2 District officer
    s2 = client.post("/api/clock/skip", json={"days": 3})
    c2 = s2.json()["cases"][0]
    assert c2["status"] == "Escalated"
    assert c2["escalation_level"] == 2
    assert c2["escalation_target"] == "District officer"

    # Third overdue -> capped at Level 2
    s3 = client.post("/api/clock/skip", json={"days": 3})
    c3 = s3.json()["cases"][0]
    assert c3["escalation_level"] == 2
    assert c3["escalation_target"] == "District officer"


def test_rating_good_closes_and_poor_reopens_one_level_higher():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Kiran, village Anand, ward 2. Street light broken.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    client.post(f"/api/cases/{cid}/confirm", json={"confirm": True})
    client.post(f"/api/cases/{cid}/officer/resolve")

    # Poor rating even with fixed=True reopens one level higher (0 -> 1 Taluka officer)
    r_poor = client.post(f"/api/cases/{cid}/feedback", json={"fixed": True, "rating": "Poor"})
    assert r_poor.status_code == 200
    c = r_poor.json()["case"]
    assert c["status"] == "In Progress"
    assert c["priority"] == "High"
    assert c["escalation_level"] == 1
    assert c["escalation_target"] == "Taluka officer"
    assert c["rating"] == "Poor"

    # Resolve again and close with Good rating
    client.post(f"/api/cases/{cid}/officer/resolve")
    r_good = client.post(f"/api/cases/{cid}/feedback", json={"fixed": True, "rating": "Good"})
    assert r_good.status_code == 200
    assert r_good.json()["case"]["status"] == "Closed"
    assert r_good.json()["case"]["rating"] == "Good"


def test_complaint_letter_template_en_and_gu():
    client = TestClient(main.app)
    r_en = client.post(
        "/api/speak",
        json={"text": "My name is Ramesh, village Rampur, ward 3. No water.", "lang": "en"},
    )
    cid_en = r_en.json()["case"]["id"]
    client.post(f"/api/cases/{cid_en}/confirm", json={"confirm": True})

    l_en = client.get(f"/api/cases/{cid_en}/letter")
    assert l_en.status_code == 200
    assert l_en.json()["label"] == "Draft for SWAGAT / CPGRAMS - not submitted"
    assert cid_en in l_en.json()["letter"]
    assert "Case History:" in l_en.json()["letter"]

    r_gu = client.post(
        "/api/speak",
        json={"text": "મારું નામ કમલેશ, ગામ મોરબી, વોર્ડ ૩. પાણી આવતું નથી.", "lang": "gu"},
    )
    cid_gu = r_gu.json()["case"]["id"]
    l_gu = client.get(f"/api/cases/{cid_gu}/letter")
    assert l_gu.status_code == 200
    assert "Draft for SWAGAT / CPGRAMS - not submitted" in l_gu.json()["letter"]
    assert cid_gu in l_gu.json()["letter"]
    assert "કેસ ઇતિહાસ:" in l_gu.json()["letter"]


def test_court_case_and_rti_are_blocked():
    client = TestClient(main.app)
    r1 = client.post(
        "/api/speak",
        json={"text": "My name is Amit, village Surat, ward 1. I want to file an RTI request.", "lang": "en"},
    )
    assert r1.status_code == 200
    assert r1.json()["blocked"] is True
    assert r1.json()["reason"] == "rti"
    assert "different channel" in r1.json()["message"].lower()

    r2 = client.post(
        "/api/speak",
        json={"text": "મારું નામ અમિત, ગામ સુરત, વોર્ડ ૧. મારો કોર્ટ કેસ ચાલે છે.", "lang": "gu"},
    )
    assert r2.status_code == 200
    assert r2.json()["blocked"] is True
    assert r2.json()["reason"] == "court"
    assert client.get("/api/cases").json()["cases"] == []


def test_part_a_multi_problem_detection_and_chosen_dept():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={
            "text": "My name is Ramesh, village Rampur, ward 3. No water, sewage overflow, and no electricity.",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert len(d["multiple_problems"]) == 3
    assert client.get("/api/cases").json()["cases"] == []

    r2 = client.post(
        "/api/speak",
        json={
            "text": "My name is Ramesh, village Rampur, ward 3. No water, sewage overflow, and no electricity.",
            "lang": "en",
            "chosen_department": "Water",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["case"]["department"] == "Water"


def test_part_a_department_change_history_and_deadline_from_submission():
    client = TestClient(main.app)
    r = client.post(
        "/api/speak",
        json={"text": "My name is Neha, village Anand, ward 2. No water.", "lang": "en"},
    )
    cid = r.json()["case"]["id"]
    sub = client.post(f"/api/cases/{cid}/confirm", json={"confirm": True}).json()["case"]
    dl_water = sub["deadline"]

    # Skip 1 day, then change Water (2d) -> Roads (7d): deadline must be ~submission + 7d
    client.post("/api/clock/skip", json={"days": 1})
    chg = client.post(
        f"/api/cases/{cid}/department",
        json={"department": "Roads", "actor": "officer"},
    ).json()["case"]
    dl_roads = chg["deadline"]
    assert dl_roads != dl_water

    # History must have exactly one "Submitted" and a separate "Department Changed"
    statuses = [h["to_status"] for h in chg["history"]]
    assert statuses.count("Submitted") == 1
    assert "Department Changed" in statuses

    # IST date formatting & deadline label
    assert "," in chg["created_at_ist"]
    assert "days left" in chg["deadline_label"] or "day left" in chg["deadline_label"]

    # Check deadline delta: 7 days minus 2 days = ~5 days from original submission
    from datetime import datetime
    delta_days = (datetime.fromisoformat(dl_roads) - datetime.fromisoformat(dl_water)).total_seconds() / 86400
    assert 4.9 <= delta_days <= 5.1


def test_part_a_followup_updates_same_draft_never_creates_new():
    client = TestClient(main.app)
    r1 = client.post("/api/speak", json={"text": "No water in tap", "lang": "en"})
    cid = r1.json()["case"]["id"]
    assert r1.json()["case"]["status"] == "Details Needed"
    assert r1.json()["case"]["question"] is not None

    r2 = client.post("/api/speak", json={"text": "Ramesh", "lang": "en", "case_id": cid})
    assert r2.json()["case"]["id"] == cid
    assert len(client.get("/api/cases").json()["cases"]) == 1
