import os
import sys
from typing import Any, Dict, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
STATIC_DIR = os.path.join(BASE_DIR, "static")

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import agent
import db
import llm
import rules

app = FastAPI(title="GramOS")


@app.middleware("http")
async def _ensure_db_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        db.ensure_db()
    return await call_next(request)


if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class SpeakRequest(BaseModel):
    text: str
    lang: str = "en"
    case_id: Optional[str] = None
    chosen_department: Optional[str] = None


class ConfirmRequest(BaseModel):
    confirm: bool = False
    name: Optional[str] = None
    village: Optional[str] = None
    ward: Optional[str] = None
    problem: Optional[str] = None
    department: Optional[str] = None


class DepartmentRequest(BaseModel):
    department: str
    actor: str = "user"


class FeedbackRequest(BaseModel):
    fixed: bool = True
    rating: Optional[str] = None


class SkipRequest(BaseModel):
    days: int = 3


def _enrich_case(c: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(c)
    hist = []
    for h in db.get_history(c["id"]):
        hh = dict(h)
        hh["at_ist"] = rules.format_ist(h.get("at", ""))
        hist.append(hh)
    out["history"] = hist
    out["next_action"] = agent.next_action_label(c)
    out["escalation_target"] = rules.escalation_target(int(c.get("escalation_level", 0) or 0))
    out["created_at_ist"] = rules.format_ist(c.get("created_at", ""))
    out["deadline_ist"] = rules.format_ist(c.get("deadline", ""))
    dl_lbl = rules.deadline_label(c.get("deadline", ""), db.now(), c.get("status", ""))
    out["deadline_label"] = dl_lbl
    out["is_overdue"] = (dl_lbl == "Overdue") or (c.get("status") == "Escalated")
    missing = rules.missing_fields(c)
    out["question"] = rules.missing_field_question(missing[0], c.get("lang", "en")) if missing and c.get("status") in ("New", "Details Needed") else None
    out["complaint_letter"] = rules.build_complaint_letter(c, hist)
    return out


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "offline_mode": not llm.has_api_key(),
        "now": db.now_iso(),
        "now_ist": rules.format_ist(db.now_iso()),
        "day_offset": db.get_day_offset(),
        "departments": rules.VALID_DEPARTMENTS,
    }


@app.post("/api/speak")
def speak(req: SpeakRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Please enter or speak a message.")
    lang = "gu" if req.lang == "gu" else "en"

    oo_scope = rules.is_court_or_rti(text)
    if oo_scope:
        msg = rules.out_of_scope_message(oo_scope, lang)
        db.add_agent_log(
            req.case_id or "N/A",
            "blocked_out_of_scope",
            f"Detected {oo_scope} matter; explained different channel is needed and did not submit",
        )
        return {
            "blocked": True,
            "reason": oo_scope,
            "message": msg,
            "offline_mode": not llm.has_api_key(),
        }

    existing = db.get_case(req.case_id) if req.case_id else None

    if not existing and not req.chosen_department:
        multi = rules.detect_multiple_problems(text, lang)
        if len(multi) > 1:
            q_msg = (
                "તમારા સંદેશમાં એક કરતાં વધુ સમસ્યાઓ છે. પહેલા કઈ ફરિયાદ નોંધાવવી છે?"
                if lang == "gu"
                else "Your message has several problems. Which one would you like to file first?"
            )
            return {
                "multiple_problems": multi,
                "question": q_msg,
                "original_text": rules.mask_sensitive(text),
                "offline_mode": not llm.has_api_key(),
            }

    extracted, offline = llm.extract_fields(text, lang, existing=existing)
    if req.chosen_department and req.chosen_department in rules.VALID_DEPARTMENTS:
        extracted["department"] = req.chosen_department

    if existing and existing["status"] in ("New", "Details Needed", "Ready to Submit"):
        case, question = agent.apply_followup_answer(existing["id"], text, extracted, lang)
    else:
        case = agent.create_case(extracted, text, lang=lang)
        case, question = agent.ask_details(case["id"], lang)

    return {
        "case": _enrich_case(case),
        "question": question,
        "offline_mode": offline,
    }


@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(...), lang: str = Form("en")):
    wav_bytes = await file.read()
    if not wav_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording.")
    lang_code = "gu" if lang == "gu" else "en"
    text, offline = llm.transcribe_audio(wav_bytes, lang_code)
    return {"text": text, "offline_mode": offline}


@app.post("/api/cases/{case_id}/confirm")
def confirm_case(case_id: str, req: ConfirmRequest):
    try:
        edits = {
            "name": req.name,
            "village": req.village,
            "ward": req.ward,
            "problem": req.problem,
            "department": req.department,
        }
        case = agent.submit_case(case_id, confirm=req.confirm, edits=edits)
        return {"case": _enrich_case(case)}
    except PermissionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/cases")
def list_cases():
    cases = agent.check_all_cases()
    return {"cases": [_enrich_case(c) for c in cases]}


@app.get("/api/cases/{case_id}")
def get_case(case_id: str):
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case = agent.check_status(case_id)
    return {"case": _enrich_case(case)}


@app.post("/api/cases/{case_id}/department")
def update_department(case_id: str, req: DepartmentRequest):
    try:
        case = agent.change_department(case_id, req.department, actor=req.actor)
        return {"case": _enrich_case(case)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/cases/{case_id}/officer/accept")
def officer_accept(case_id: str):
    try:
        case = agent.officer_accept(case_id)
        return {"case": _enrich_case(case)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/cases/{case_id}/officer/resolve")
def officer_resolve(case_id: str):
    try:
        case = agent.officer_resolve(case_id)
        return {"case": _enrich_case(case)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/cases/{case_id}/letter")
def get_complaint_letter(case_id: str):
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    hist = db.get_history(case_id)
    return {
        "case_id": case_id,
        "label": "Draft for SWAGAT / CPGRAMS - not submitted",
        "letter": rules.build_complaint_letter(case, hist),
    }


@app.post("/api/cases/{case_id}/feedback")
def villager_feedback(case_id: str, req: FeedbackRequest):
    try:
        rating = (req.rating or "").strip()
        if rating and rating not in rules.VALID_RATINGS:
            raise ValueError(f"Invalid rating: {rating}. Choose Good, Average, or Poor.")
        if not req.fixed or rating == "Poor":
            case = agent.reopen(case_id, rating=rating)
        else:
            case = agent.close_case(case_id, rating=rating)
        return {"case": _enrich_case(case)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/clock/skip")
def skip_clock(req: SkipRequest):
    offset = db.skip_days(req.days)
    cases = agent.check_all_cases()
    return {
        "day_offset": offset,
        "now": db.now_iso(),
        "cases": [_enrich_case(c) for c in cases],
    }


@app.get("/api/agent-log")
def get_agent_log():
    logs = []
    for l in db.list_agent_logs():
        ll = dict(l)
        ll["at_ist"] = rules.format_ist(l.get("at", ""))
        logs.append(ll)
    return {"logs": logs}


@app.post("/api/reset")
def reset_demo():
    db.reset_db()
    return {"ok": True, "day_offset": 0, "now": db.now_iso()}
